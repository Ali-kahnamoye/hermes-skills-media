# Notice — provenance and licenses

This repository is the **media** slice of a Hermes Agent profile's `skills/` directory, published as a
backup and as a browsable library. The complete archive (all categories) lives in
[hermes-skills](https://github.com/Ali-kahnamoye/hermes-skills).

## Where the content comes from

| Group | Origin |
|---|---|
| Profile-authored skills | Written or heavily edited in this Hermes profile |
| Upstream open-source bundles | Vendored from third-party projects (e.g. Ruflo by ruvnet, MIT; the ECC engineering set) |
| Agent-vendor skills | e.g. Anthropic's document skills — see the `LICENSE` file inside those skills |
| Community / hub skills | Installed from the Hermes skills catalog; each keeps its own author and license |

## Licensing

- Every skill keeps the `author`, `license` and `source` fields it shipped with in its own `SKILL.md`
  frontmatter. Where a skill declares no license, treat it as "all rights reserved by its author".
- The packaging added here — `install.sh`, `install.ps1`, `tools/build_index.py`, `tools/sync.sh`,
  `tools/sync.ps1`, `README.md`, `index.json` — is MIT licensed.
- If you reuse a skill from here, check that skill's own frontmatter or `LICENSE` file first. Nothing in
  this repository grants you rights the original author did not grant.

## Privacy

Before publishing, the snapshot was scanned for credentials (GitHub tokens, AWS keys,
private keys, generic API-key patterns); only placeholder values were found. Personal
identifiers (Windows user name, e-mail, student ids, chat ids, account handle in skill
text) were removed and replaced with placeholders such as `<user>`, `<username>`,
`<email>`, `<student-id>`. Machine-specific paths use the same placeholders; adjust them
if you clone this to another machine.
