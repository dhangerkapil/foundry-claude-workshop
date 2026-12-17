"""Provision notebook49 on an explicit existing Foundry project; retain evidence.

No existing agent/policy is changed. Never delete anything. Each effect is
journalled before and after so a resumed runner reuses its own receipts.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

import httpx
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AgentEndpointConfig,
    CodeConfiguration,
    CodeInterpreterToolboxTool,
    FixedRatioVersionSelectionRule,
    HostedAgentDefinition,
    ProtocolConfiguration,
    ProtocolVersionRecord,
    RaiConfig,
    ResponsesProtocolConfiguration,
    VersionSelector,
)
from azure.core.exceptions import ResourceNotFoundError

from fsi_workshop.auth import ARM_SCOPE, get_credential
from fsi_workshop.budget import BudgetGuard
from fsi_workshop.config import get_config, repo_root
from fsi_workshop.foundry_agents import create_toolbox, project_endpoint, zip_source
from fsi_workshop.hosted_lab import (
    allow_hosts,
    egress_policy_payload,
    inspect_guardrail_attachment,
    stage_runtime,
)
from fsi_workshop.rai_policy import policy_readback_matches

ROOT = repo_root()
agentbus = shutil.which('agentbus')
if not agentbus and os.environ.get('LOCALAPPDATA'):
    candidate = Path(os.environ['LOCALAPPDATA']) / 'AgentBus/bin/agentbus.cmd'
    agentbus = str(candidate) if candidate.is_file() else None
if not agentbus and (ROOT / '.agents/coord').is_dir():
    raise RuntimeError('AgentBus project found but CLI is unavailable; refusing uncoordinated cloud work')
if agentbus:
    # Resolved local AgentBus executable; fixed arguments and no shell.
    enabled = subprocess.run([agentbus, 'is-enabled', str(ROOT)], check=False, timeout=30)  # noqa: S603
    if enabled.returncode == 1:
        raise SystemExit('AgentBus is disabled for this repository')
    if enabled.returncode:
        raise RuntimeError('Could not verify this repository AgentBus state')
ROLE = '53ca6127-db72-4b80-b1b0-d745d6d5456d'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--mode', choices=['audit', 'enforced', 'dangling', 'all'], default='all')
parser.add_argument('--subscription', required=True)
parser.add_argument('--resource-group', required=True)
parser.add_argument('--tenant', default=os.environ.get('AZURE_TENANT_ID'))
parser.add_argument('--model-role', choices=['small', 'sonnet'], default='small')
parser.add_argument('--output-dir', type=Path, default=ROOT / '.artifacts/nb49')
parser.add_argument('--baseline-agent', default='fsiws-hosted-analyst')
parser.add_argument('--prepare-only', action='store_true')
# azd is the documented route. 'sdk' submits Audit/Enforced through the same
# create_version_from_code surface the dangling variant uses (same staged code,
# definition, RAI attachment, pinning and grants); the receipt records the route.
parser.add_argument('--deploy-route', choices=['azd', 'sdk'], default='azd')
args = parser.parse_args()
subscription = str(uuid.UUID(args.subscription))
tenant = str(uuid.UUID(args.tenant))
for key, selected in [('AZURE_SUBSCRIPTION_ID', subscription), ('AZURE_TENANT_ID', tenant)]:
    if os.environ.get(key) and str(uuid.UUID(os.environ[key])) != selected:
        raise ValueError(f'{key} differs from explicitly selected environment')
    os.environ[key] = selected
OUT = args.output_dir.resolve()
if not OUT.is_relative_to((ROOT / '.artifacts').resolve()):
    raise ValueError('Private evidence must stay under this repo .artifacts')
OUT.mkdir(parents=True, exist_ok=True)
RECEIPT = OUT / 'hosted-live.json'
BASELINE = args.baseline_agent
_, config = get_config()
endpoint = project_endpoint()
parsed = urlparse(endpoint)
if (parsed.scheme != 'https' or parsed.hostname != config.foundry.resource + '.services.ai.azure.com'
        or not parsed.path.startswith('/api/projects/') or len(parsed.path.strip('/').split('/')) != 3):
    raise ValueError('Project endpoint must name a project on the configured account')
if not re.fullmatch(r'[A-Za-z0-9_.()-]{1,90}', args.resource_group):
    raise ValueError('Expected a resource group name, not an ID')
scope = f'/subscriptions/{subscription}/resourceGroups/{args.resource_group}/providers/Microsoft.CognitiveServices/accounts/{config.foundry.resource}'
project_id = scope + '/projects/' + parsed.path.rstrip('/').split('/')[-1]
role = args.model_role
model = config.role(role)
base_stage = stage_runtime(OUT / 'hosted-base', model_role=role)
code = zip_source(base_stage / 'runtime')
code_sha = hashlib.sha256(code).hexdigest()
run_key = code_sha[:12]
state = json.loads(RECEIPT.read_text(encoding='utf-8')) if RECEIPT.exists() else {
    'started': datetime.now(UTC).isoformat(), 'scope': scope, 'endpoint': endpoint,
    'model': model.deployment, 'code_sha256': code_sha, 'variants': {}, 'operations': [],
    'cost_limitation': 'Hosted compute, interpreter session and baseline agent usage are separate unmeasured meters.',
}
if state['code_sha256'] != code_sha:
    raise RuntimeError('Runtime changed since the live receipt; preserve it and use a new receipt filename deliberately')
if (state['scope'].lower() != scope.lower() or state['endpoint'] != endpoint
        or state['model'] != model.deployment):
    raise PermissionError('Evidence folder belongs to a different environment or model; refusing reuse')


def save():
    RECEIPT.write_text(json.dumps(state, indent=2, default=str), encoding='utf-8')


def operation(kind, **details):
    state['operations'].append({'at': datetime.now(UTC).isoformat(), 'kind': kind, **details})
    save()


save()
credential = get_credential()
token = credential.get_token(ARM_SCOPE).token
encoded_claims = token.split('.')[1]
claims = json.loads(base64.urlsafe_b64decode(encoded_claims + '=' * (-len(encoded_claims) % 4)))
if claims.get('tid', '').lower() != tenant.lower():
    raise PermissionError('Credential resolved to a different tenant')
with httpx.Client(timeout=90, headers={'Authorization': 'Bearer ' + token}) as arm:
    existing_project = arm.get('https://management.azure.com' + project_id, params={'api-version': '2026-09-01'})
    existing_project.raise_for_status()
    if existing_project.json()['id'].lower() != project_id.lower():
        raise RuntimeError('Existing project readback differs from requested target')
client = AIProjectClient(endpoint=endpoint, credential=credential, allow_preview=True, retry_total=0)
guard = BudgetGuard(max_usd=0.50, max_requests=4, label='notebook49-live')


def prepare():
    """Create absent policies/toolbox; never change an existing policy or default."""
    prepared = {'scope': scope, 'endpoint': endpoint, 'policies': {}}
    with httpx.Client(timeout=90, headers={'Authorization': 'Bearer ' + credential.get_token(ARM_SCOPE).token}) as arm:
        uri = 'https://management.azure.com' + scope + '/raiPolicies'
        listing = arm.get(uri, params={'api-version': '2026-09-01'})
        listing.raise_for_status()
        before_path = OUT / 'rai-policies-before.json'
        if not before_path.exists():
            before_path.write_text(json.dumps(listing.json(), indent=2), encoding='utf-8')
        for mode in ['Audit', 'Enforced']:
            wanted = egress_policy_payload(allow_hosts(endpoint), mode=mode)
            suffix = hashlib.sha256(json.dumps(wanted, sort_keys=True).encode()).hexdigest()[:12]
            name = f'fsiws-nb49-{mode.lower()}-{suffix}'
            target = uri + '/' + name
            current = arm.get(target, params={'api-version': '2026-09-01'})
            if current.status_code == 404:
                operation('policy-create-start', name=name, mode=mode,
                          undo='Retire this exact new policy only after its lab agents are retired.')
                created = arm.put(target, params={'api-version': '2026-09-01'}, json=wanted)
                created.raise_for_status()
                operation('policy-created', name=name, mode=mode)
            else:
                current.raise_for_status()
            readback = arm.get(target, params={'api-version': '2026-09-01'})
            readback.raise_for_status()
            actual = readback.json()
            if not policy_readback_matches(wanted, actual):
                raise RuntimeError('Existing policy differs; refusing to update it')
            prepared['policies'][mode] = actual
            (OUT / 'hosted-preparation.json').write_text(json.dumps(prepared, indent=2), encoding='utf-8')
        after = arm.get(uri, params={'api-version': '2026-09-01'})
        after.raise_for_status()
        by_name = {p['name']: p for p in after.json()['value']}
        original = json.loads(before_path.read_text(encoding='utf-8'))['value']
        if any(by_name.get(p['name']) != p for p in original):
            raise RuntimeError('Existing policies changed; reconcile before deployment')
    operation('toolbox-create-or-reuse-start', name='fsiws-nb49-toolbox',
              undo='Retire only newly created notebook49 toolbox versions through cleanup owner.')
    toolbox = create_toolbox('fsiws-nb49-toolbox', tools=[CodeInterpreterToolboxTool(
        name='meridian_arithmetic', description='Convert a bounded synthetic D07 payment amount to cents.')],
        description='purpose=fsi-workshop; fixed host-owned D07 arithmetic; no payment rail',
        make_default=False, client=client)
    prepared['toolbox'] = toolbox.as_dict()
    prepared['toolbox_endpoint'] = f'{endpoint}/toolboxes/{toolbox.name}/versions/{toolbox.version}/mcp?api-version=v1'
    prepared['existing_policies_unchanged'] = True
    (OUT / 'hosted-preparation.json').write_text(json.dumps(prepared, indent=2), encoding='utf-8')
    operation('toolbox-prepared', name=toolbox.name, version=str(toolbox.version))
    return prepared


def cli(arguments, folder, label):
    azd = shutil.which('azd')
    if not azd:
        raise RuntimeError('azd is not installed or not on PATH')
    log = OUT / f'azd-{label}.log'
    with log.open('a', encoding='utf-8') as handle:
        # Resolved azd executable; arguments are assembled by this driver, without a shell.
        outcome = subprocess.run([azd, *arguments], cwd=folder, stdout=handle,  # noqa: S603
                                 stderr=subprocess.STDOUT, timeout=1500, check=False)
    if outcome.returncode:
        raise RuntimeError(f'azd {arguments[0]} failed with exit {outcome.returncode}; inspect {log}')


def invoke(name, prompt):
    with client.get_openai_client(agent_name=name) as bound:
        answer = bound.with_options(max_retries=0, timeout=180).responses.create(input=prompt)
    return answer.output_text


def baseline(label):
    if label in state:
        return
    response = invoke(BASELINE, 'Reply exactly HOSTED_REGRESSION_OK. Do not call any tools.')
    if 'HOSTED_REGRESSION_OK' not in response:
        raise RuntimeError('Existing notebook36 agent did not return the baseline marker')
    state[label] = {'agent': BASELINE, 'marker_returned': True, 'at': datetime.now(UTC).isoformat()}
    save()


def wait_active(name):
    deadline = time.monotonic() + 1200
    while time.monotonic() < deadline:
        versions = list(client.agents.list_versions(agent_name=name))
        if versions:
            version = max(versions, key=lambda row: int(row.version))
            status = str(getattr(version.status, 'value', version.status)).lower()
            if status in {'active', 'ready', 'succeeded'}:
                return version
            if status in {'failed', 'disabled', 'error'}:
                raise RuntimeError(f'{name} provisioning returned {status}')
        time.sleep(10)
    raise TimeoutError(f'{name} did not become active within 20 minutes')


def grant_new_identity(name):
    details = client.agents.get(agent_name=name)
    principal = getattr(getattr(details, 'instance_identity', None), 'principal_id', None)
    if not principal:
        raise RuntimeError('New hosted agent has no managed identity readback')
    assignment = str(uuid.uuid5(uuid.NAMESPACE_URL, scope + principal + ROLE))
    resource_id = scope + '/providers/Microsoft.Authorization/roleAssignments/' + assignment
    desired = {'roleDefinitionId': f'/subscriptions/{subscription}/providers/Microsoft.Authorization/roleDefinitions/{ROLE}',
               'principalId': principal, 'principalType': 'ServicePrincipal'}
    with httpx.Client(timeout=90, headers={'Authorization': 'Bearer ' + credential.get_token(ARM_SCOPE).token}) as arm:
        uri = 'https://management.azure.com' + resource_id
        current = arm.get(uri, params={'api-version': '2022-04-01'})
        if current.status_code == 404:
            operation('rbac-start', agent=name, resource_id=resource_id,
                      undo='Cleanup owner may remove this exact newly created role assignment only.')
            created = arm.put(uri, params={'api-version': '2022-04-01'}, json={'properties': desired})
            created.raise_for_status()
            operation('rbac-created', agent=name, resource_id=resource_id)
        else:
            current.raise_for_status()
            if any(current.json()['properties'].get(k) != v for k, v in desired.items()):
                raise RuntimeError('Existing role assignment differs; refusing to change it')
        current = arm.get(uri, params={'api-version': '2022-04-01'})
        current.raise_for_status()
        readback = current.json()
        if readback['properties'].get('scope', '').lower() != scope.lower():
            raise RuntimeError('Foundry User was not assigned at account scope')
    return {'principal_id': principal, 'assignment': readback}


def deploy(mode):
    name = f'fsiws-nb49-{mode}-{run_key}'
    entry = state['variants'].setdefault(mode, {'name': name})
    if entry.get('platform_behavior') == 'reference_rejected':
        return entry
    if mode == 'dangling':
        policy_id = scope + '/raiPolicies/fsiws-nb49-missing-' + run_key
    else:
        policy_id = preparation['policies'][mode.capitalize()]['id']
    try:
        existing = client.agents.get(agent_name=name)
    except ResourceNotFoundError:
        existing = None
    if existing is not None and not entry.get('deploy_started'):
        raise RuntimeError('Agent already existed without our operation journal; refusing mutation')
    if existing is None:
        entry['deploy_started'] = True
        entry['policy_id'] = policy_id
        operation('deploy-start', agent=name, mode=mode,
                  undo='Cleanup owner may retire only this new agent and its own retained evidence.')
        entry['deploy_route'] = 'sdk' if mode == 'dangling' else args.deploy_route
        if mode == 'dangling':
            # Deliberately absent policy only on a new isolated diagnostic agent.
            # azd validates resource existence, so this negative uses the documented SDK surface.
            with httpx.Client(timeout=90, headers={'Authorization': 'Bearer ' + credential.get_token(ARM_SCOPE).token}) as arm:
                absent = arm.get('https://management.azure.com' + policy_id,
                                 params={'api-version': '2026-09-01'})
                if absent.status_code != 404:
                    raise RuntimeError('Negative-test policy unexpectedly exists or cannot be verified absent')
        if entry['deploy_route'] == 'sdk':
            definition = HostedAgentDefinition(cpu='0.5', memory='1Gi',
                code_configuration=CodeConfiguration(runtime='python_3_13', entry_point=['python', 'main.py'],
                                                     dependency_resolution='remote_build'),
                environment_variables={'FOUNDRY_PROJECT_ENDPOINT': endpoint, 'ANTHROPIC_MODEL': model.deployment,
                                       'TOOLBOX_ENDPOINT': preparation['toolbox_endpoint'], 'PYTHONNOUSERSITE': '1'},
                protocol_versions=[ProtocolVersionRecord(protocol='responses', version='2.0.0')],
                rai_config=RaiConfig(rai_policy_name=policy_id))
            class CodeStream(io.BytesIO):
                name = 'code.zip'
            try:
                client.agents.create_version_from_code(agent_name=name, definition=definition,
                    code=CodeStream(code), metadata={'purpose': 'fsi-workshop', 'fsiws_content_sha256': code_sha})
            except Exception as exc:
                if mode != 'dangling':
                    raise
                entry['creation_error'] = {'type': type(exc).__name__, 'detail': str(exc),
                    'status_code': getattr(exc, 'status_code', None), 'at': datetime.now(UTC).isoformat()}
                if getattr(exc, 'status_code', None) == 400 and any(
                        word in str(exc).lower() for word in ('rai', 'policy', 'guardrail')):
                    entry['platform_behavior'] = 'reference_rejected'
                    entry['definition'] = definition.as_dict()
                    entry['application_readiness'] = inspect_guardrail_attachment(entry['definition'], {})
                    save()
                    return entry
                save()
                raise
        else:
            folder = stage_runtime(OUT / f'deploy-{mode}', model_role=role)
            # azd 1.41's agent validation reads the service name before environment
            # substitution, so the private stage carries this run's exact new name.
            manifest = folder / 'azure.yaml'
            text = manifest.read_text(encoding='utf-8')
            if text.count('${FSIWS_HOSTED_AGENT_NAME}') != 1 or not re.fullmatch(r'fsiws-nb49-[a-z]+-[0-9a-f]{12}', name):
                raise RuntimeError('Unexpected staged manifest or agent name; refusing to deploy')
            manifest.write_text(text.replace('${FSIWS_HOSTED_AGENT_NAME}', name), encoding='utf-8')
            env_name = 'fsiws-nb49-' + mode + '-' + code_sha[:8]
            if not (folder / '.azure' / env_name).exists():
                cli(['env', 'new', env_name, '--no-prompt'], folder, mode)
            for key, value in {'AZURE_SUBSCRIPTION_ID': subscription, 'AZURE_TENANT_ID': os.environ['AZURE_TENANT_ID'],
                'FOUNDRY_PROJECT_ENDPOINT': endpoint, 'FSIWS_HOSTED_AGENT_NAME': name,
                'ANTHROPIC_MODEL': model.deployment, 'TOOLBOX_ENDPOINT': preparation['toolbox_endpoint'],
                'RAI_POLICY_ID': policy_id}.items():
                cli(['env', 'set', key, value], folder, mode)
            cli(['ai', 'project', 'add', '--project-id', project_id, '--no-prompt'], folder, mode)
            cli(['deploy', 'fsiws-nb49-hardened', '--no-prompt'], folder, mode)
        operation('deploy-submitted', agent=name, mode=mode)
    version = wait_active(name)
    entry['version'] = str(version.version)
    entry['definition'] = version.definition.as_dict()
    attached = entry['definition'].get('rai_config', {}).get('rai_policy_name', '')
    if attached.rsplit('/', 1)[-1] != policy_id.rsplit('/', 1)[-1]:
        raise RuntimeError('Deployed version does not read back the intended scoped RAI attachment')
    operation('pin-new-endpoint', agent=name, version=str(version.version),
              undo='Retire this exact new lab agent through the cleanup owner.')
    # Metadata is set on the version at creation; azure-ai-projects 2.12 update_details
    # accepts only the endpoint and card.
    client.agents.update_details(agent_name=name,
        agent_endpoint=AgentEndpointConfig(version_selector=VersionSelector(
            version_selection_rules=[FixedRatioVersionSelectionRule(
                agent_version=str(version.version), traffic_percentage=100)]),
            protocol_configuration=ProtocolConfiguration(responses=ResponsesProtocolConfiguration())))
    endpoint_readback = client.agents.get(agent_name=name).agent_endpoint.as_dict()
    rules = endpoint_readback['version_selector']['version_selection_rules']
    if len(rules) != 1 or rules[0]['agent_version'] != str(version.version) or rules[0]['traffic_percentage'] != 100:
        raise RuntimeError('New endpoint did not pin the just-created version')
    entry['endpoint'] = endpoint_readback
    entry['identity_rbac'] = grant_new_identity(name)
    save()
    return entry


try:
    preparation = prepare()
    if args.prepare_only:
        print('Prepared scoped policies and immutable toolbox; no hosted deployment requested.', flush=True)
        raise SystemExit(0)
    baseline('baseline_before')
    modes = ['audit', 'enforced', 'dangling'] if args.mode == 'all' else [args.mode]
    for mode in modes:
        entry = deploy(mode)
        if entry.get('platform_behavior') == 'reference_rejected':
            continue
        name = entry['name']
        for label, prompt in [('policy_gate', 'FSIWS_POLICY_TEST'), ('allowed', 'FSIWS_EGRESS_ALLOWED'),
                              ('denied', 'FSIWS_EGRESS_DENIED')]:
            if label not in entry:
                entry[label] = json.loads(invoke(name, prompt))
                save()
        if mode == 'enforced' and 'claude_response' not in entry:
            entry['toolbox_call'] = json.loads(invoke(name, 'FSIWS_TOOLBOX_TEST'))
            if not entry['toolbox_call']['tool_calls']:
                raise RuntimeError('No successful tools/call receipt')
            prompt = 'Draft one sentence asking a human to review the staged synthetic payment. No approval is granted.'
            guard.check_before_request(model, 13000, 800)
            response = json.loads(invoke(name, prompt))
            guard.record(model, response)
            entry['claude_response'] = response
            entry['claude_usage'] = guard.usage.as_dict()
            save()
            baseline('baseline_after_enforced')
        policies = {p['name']: p for p in preparation['policies'].values()}
        entry['application_readiness'] = inspect_guardrail_attachment(entry['definition'], policies)
        save()
    if all(mode in state['variants'] for mode in ['audit', 'enforced', 'dangling']):
        audit, enforced, dangling = (state['variants'][mode] for mode in ['audit', 'enforced', 'dangling'])
        if not 200 <= audit['denied']['status_code'] < 400:
            raise RuntimeError('Audit probe did not establish reachability of the denied destination')
        denied = enforced['denied']
        if denied['status_code'] not in {401, 403} and not denied.get('network_error'):
            raise RuntimeError('Enforced egress did not block the disallowed destination')
        if not 200 <= enforced['allowed']['status_code'] < 400:
            raise RuntimeError('Enforced allowed destination was not reachable')
        if dangling.get('platform_behavior') == 'reference_rejected':
            state['dangling_fail_open_observed'] = False
            state['dangling_reference_rejected'] = True
        else:
            if not 200 <= dangling['denied']['status_code'] < 400:
                raise RuntimeError('Dangling attachment outcome requires evidence review')
            state['dangling_fail_open_observed'] = True
        if dangling['application_readiness']['ready']:
            raise RuntimeError('Application readiness incorrectly accepted a dangling reference')
        state['paired_egress_pass'] = True
        # Verify original account-level RAI resources retained their exact state.
        original = json.loads((OUT / 'rai-policies-before.json').read_text(encoding='utf-8'))['value']
        with httpx.Client(timeout=90, headers={'Authorization': 'Bearer ' + credential.get_token(ARM_SCOPE).token}) as arm:
            now = arm.get('https://management.azure.com' + scope + '/raiPolicies', params={'api-version': '2026-09-01'})
            now.raise_for_status()
        by_name = {p['name']: p for p in now.json()['value']}
        if any(by_name.get(policy['name']) != policy for policy in original):
            raise RuntimeError('An original RAI policy changed; reconcile before acceptance')
        state['existing_policies_unchanged'] = True
        state['finished'] = datetime.now(UTC).isoformat()
        save()
    print(json.dumps({'mode': args.mode, 'receipt': str(RECEIPT), 'variants': list(state['variants'])}), flush=True)
finally:
    client.close()
