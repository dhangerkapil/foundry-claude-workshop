# Mandate review steps (synthetic)

- Work from tool output only. Every number in the answer must come from `check_mandate`,
  `get_portfolio` or `score_concentration`.
- Breaches are listed by clause: IPS-1 single issuer, IPS-2 sector, IPS-3 cash minimum.
  IPS-4 says any change is reviewed and documented by the advisor first.
- A good proposal cures the most breaches with the fewest changes. Trimming an over-limit position
  into cash can cure an issuer, a sector and a cash breach at the same time.
- State the target weight, not a share count. The advisor sizes the order.
- If the advisor declines a proposal, do not propose it again in the same session; summarise the open
  breaches instead.
