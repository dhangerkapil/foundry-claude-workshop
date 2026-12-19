"""AST guard against destructive cloud calls in workshop Python and notebook specs.

The workshop shares persistent resources: cleanup instructions belong in
``docs/delivery/cleanup.md``, never in executable lab code. Match operation names
rather than a fixed SDK resource list so Foundry, Search, memory, evaluations,
routines, toolboxes, skills, agents and connections all receive the same guard.
Unknown client types are deliberately treated conservatively. This is a static
review aid, not a sandbox for dynamically constructed or executed Python.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SEARCH_ROOTS = ("src", "scripts", "notebooks_src", "tests")

# Exact (repo-relative file, function, resolved API) exceptions, with a reason.
# These permit local files only. Never exempt a whole file or a cloud client.
LOCAL_FILE_CLEANUP = {
    ("src/fsi_workshop/cli.py", "cmd_cleanup", "shutil.rmtree"):
        "Removes only the repository's local .artifacts and runs directories.",
}


@dataclass(frozen=True)
class Violation:
    line: int
    call: str
    reason: str


# Only literal call targets, strings and a kwargs dictionary's method value are
# tracked. Alternatives join at an if/else; no code is executed or imported.
Values = frozenset[str]
Bindings = tuple[dict[str, Values], dict[str, Values], dict[str, Values]]


def destructive_name(name: str) -> bool:
    """SDK delete operations, including future resource-specific variants."""
    name = name.lower()
    return name == "delete" or name.startswith(("delete_", "purge", "begin_delete"))


def python_sources(root: Path = REPO_ROOT) -> list[Path]:
    return [
        path
        for folder in SEARCH_ROOTS
        for path in sorted((root / folder).rglob("*.py"))
        if not {"__pycache__", ".ipynb_checkpoints"}.intersection(path.parts)
    ]


def executable_source(path: Path) -> str:
    """Blank notebook prose, retaining original source line numbers."""
    text = path.read_text(encoding="utf-8")
    if "notebooks_src" not in path.parts:
        return text
    keep: list[str] = []
    in_code = False
    for line in text.splitlines():
        if line.strip() in {"#%% md", "#%% code"}:
            in_code = line.strip() == "#%% code"
            keep.append("")
        else:
            keep.append(line if in_code else "")
    return "\n".join(keep)


class _Scanner(ast.NodeVisitor):
    def __init__(self, path: str) -> None:
        self.path = path
        self.scope: list[str] = []
        self.aliases: dict[str, Values] = {}
        self.strings: dict[str, Values] = {}
        self.methods: dict[str, Values] = {}
        self.frames: list[tuple[str, Bindings]] = []
        self.hits: list[Violation] = []

    def snapshot(self) -> Bindings:
        return self.aliases.copy(), self.strings.copy(), self.methods.copy()

    def restore(self, state: Bindings) -> None:
        self.aliases, self.strings, self.methods = (mapping.copy() for mapping in state)

    def lexical_parent(self) -> Bindings:
        # A class namespace is not a closure for a method or a nested class.
        state = self.snapshot()
        for kind, outer in reversed(self.frames):
            if kind != "class":
                break
            state = outer
        return state

    def names(self, node: ast.AST) -> Values:
        if isinstance(node, ast.Name):
            return self.aliases.get(node.id, frozenset({node.id}))
        if isinstance(node, ast.Attribute):
            return frozenset(f"{prefix}.{node.attr}".lstrip(".")
                             for prefix in self.names(node.value) or {""})
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "getattr" and len(node.args) >= 2):
            return frozenset(f"{prefix}.{attribute}".lstrip(".")
                             for prefix in self.names(node.args[0]) or {""}
                             for attribute in self.literal_strings(node.args[1]))
        if isinstance(node, ast.IfExp):
            return self.names(node.body) | self.names(node.orelse)
        return frozenset()

    def literal_strings(self, node: ast.AST) -> Values:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return frozenset({node.value})
        if isinstance(node, ast.Name):
            return self.strings.get(node.id, frozenset())
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return frozenset(left + right for left in self.literal_strings(node.left)
                             for right in self.literal_strings(node.right))
        if isinstance(node, ast.JoinedStr):
            result = frozenset({""})
            for value in node.values:
                result = frozenset(left + right for left in result
                                   for right in self.literal_strings(value))
            return result
        if isinstance(node, ast.FormattedValue) and node.conversion == -1 and node.format_spec is None:
            return self.literal_strings(node.value)
        if isinstance(node, ast.IfExp):
            return self.literal_strings(node.body) | self.literal_strings(node.orelse)
        # http.HTTPMethod.DELETE and similar verb enums are conventional REST inputs.
        if isinstance(node, ast.Attribute) and node.attr.upper() == "DELETE":
            return frozenset({"DELETE"})
        return frozenset()

    def keyword_methods(self, node: ast.AST) -> Values:
        if isinstance(node, ast.Name):
            return self.methods.get(node.id, frozenset())
        if isinstance(node, ast.IfExp):
            return self.keyword_methods(node.body) | self.keyword_methods(node.orelse)
        result: Values = frozenset()
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                if key is None:
                    result |= self.keyword_methods(value)
                elif "method" in self.literal_strings(key):
                    result |= self.literal_strings(value)
        return result

    def bind(self, name: str, value: ast.AST | None = None) -> None:
        self.aliases[name] = (self.names(value) if value is not None else frozenset()) or frozenset({name})
        self.strings[name] = self.literal_strings(value) if value is not None else frozenset()
        self.methods[name] = self.keyword_methods(value) if value is not None else frozenset()

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            name = alias.asname or alias.name.split(".")[0]
            self.bind(name)
            self.aliases[name] = frozenset({alias.name if alias.asname else name})

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            name = alias.asname or alias.name
            self.bind(name)
            self.aliases[name] = frozenset({f"{node.module}.{alias.name}"})

    def visit_Assign(self, node: ast.Assign) -> None:
        self.generic_visit(node)
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.bind(target.id, node.value)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value is not None:
            self.visit_Assign(ast.Assign(targets=[node.target], value=node.value))

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.visit_function(node, list(node.body), node.name)
        self.bind(node.name)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self.visit_function(node, [node.body], "<lambda>")

    def visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda,
                       body: list[ast.AST], name: str) -> None:
        outer = self.snapshot()
        arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        arguments.extend(argument for argument in (node.args.vararg, node.args.kwarg)
                         if argument is not None)
        positional = [*node.args.posonlyargs, *node.args.args]
        defaults = list(zip(positional[len(positional) - len(node.args.defaults):],
                            node.args.defaults, strict=True))
        defaults.extend(zip(node.args.kwonlyargs, node.args.kw_defaults, strict=True))
        # Defaults/decorators run in the defining scope before parameters shadow
        # outer names. Preserve the default values before entering the body.
        default_values = {}
        for argument, default in defaults:
            if default is not None:
                self.visit(default)
                default_values[argument.arg] = (
                    self.names(default), self.literal_strings(default), self.keyword_methods(default)
                )
        for expression in [*getattr(node, "decorator_list", []), getattr(node, "returns", None),
                           *(argument.annotation for argument in arguments)]:
            if expression is not None:
                self.visit(expression)
        self.restore(self.lexical_parent())
        for argument in arguments:
            self.bind(argument.arg)
        for name, (aliases, strings, methods) in default_values.items():
            self.aliases[name] = aliases or frozenset({name})
            self.strings[name], self.methods[name] = strings, methods
        self.scope.append(name)
        self.frames.append(("function", outer))
        for statement in body:
            self.visit(statement)
        self.frames.pop()
        self.scope.pop()
        self.restore(outer)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        outer = self.snapshot()
        for expression in [*node.decorator_list, *node.bases, *(kw.value for kw in node.keywords)]:
            self.visit(expression)
        self.restore(self.lexical_parent())
        self.scope.append(node.name)
        self.frames.append(("class", outer))
        for statement in node.body:
            self.visit(statement)
        self.frames.pop()
        self.scope.pop()
        self.restore(outer)
        self.bind(node.name)

    def visit_If(self, node: ast.If) -> None:
        self.visit(node.test)
        initial = self.snapshot()
        outcomes = []
        for branch in (node.body, node.orelse):
            self.restore(initial)
            for statement in branch:
                self.visit(statement)
            outcomes.append(self.snapshot())
        joined = []
        for index in range(len(initial)):
            keys = outcomes[0][index].keys() | outcomes[1][index].keys()
            joined.append({key: outcomes[0][index].get(key, frozenset())
                           | outcomes[1][index].get(key, frozenset()) for key in keys})
        self.restore((joined[0], joined[1], joined[2]))

    def visit_Call(self, node: ast.Call) -> None:
        names = self.names(node.func) or frozenset({"<call>"})
        # The syntactic operation name is itself part of the policy. A branch
        # or reassignment must not conceal a call spelled delete_agent(...).
        if isinstance(node.func, ast.Name) and destructive_name(node.func.id):
            names |= {node.func.id}
        # request/build_request/HttpRequest/Request take the verb first. A method
        # keyword covers urllib Request and wrappers irrespective of their name.
        verbs: Values = frozenset()
        for keyword in node.keywords:
            if keyword.arg == "method":
                verbs |= self.literal_strings(keyword.value)
            elif keyword.arg is None:
                verbs |= self.keyword_methods(keyword.value)
        for name in names:
            leaf = name.rsplit(".", 1)[-1].lower()
            reason = ""
            if destructive_name(leaf):
                reason = "destructive SDK/HTTP operation"
            elif leaf in {"unlink", "rmtree"} or name in {"os.remove", "os.unlink"}:
                key = (self.path, ".".join(self.scope), name)
                if key not in LOCAL_FILE_CLEANUP:
                    reason = "local-file cleanup needs a reviewed allow-list entry"
            call_verbs = verbs
            if leaf in {"request", "build_request", "httprequest"} and node.args:
                call_verbs |= self.literal_strings(node.args[0])
            if any(verb.upper() == "DELETE" for verb in call_verbs):
                reason = "REST DELETE request"
            if reason:
                self.hits.append(Violation(node.lineno, name, reason))
        self.generic_visit(node)


def scan_source(source: str, path: str = "<source>") -> list[Violation]:
    """Scan executable Python; syntax errors fail rather than silently skip it."""
    scanner = _Scanner(path)
    scanner.visit(ast.parse(source, filename=path))
    return sorted(scanner.hits, key=lambda hit: (hit.line, hit.call))


def main() -> int:
    failures: list[str] = []
    sources = python_sources()
    for path in sources:
        relative = path.relative_to(REPO_ROOT).as_posix()
        try:
            for hit in scan_source(executable_source(path), relative):
                failures.append(f"{relative}:{hit.line}: {hit.call}: {hit.reason}")
        except SyntaxError as exc:
            failures.append(f"{relative}:{exc.lineno}: does not parse: {exc.msg}")
    if failures:
        print("\n".join(failures))
        print("Document cloud cleanup in docs/delivery/cleanup.md instead.")
        return 1
    print(f"No destructive calls in {len(sources)} Python sources/specs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
