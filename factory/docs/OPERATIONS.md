# Factory operation

## Offline setup and sharing

Work on codex/preproduction-factory. Production can fetch this branch and read or cherry-pick it. Keep code, text packages, recipes and reports in Git. Restore existing images with the verified references or the native vault fetcher during environment setup. Before restoring composite scenes, consult the production handoff because that native builder temporarily writes the vault. Stage such restores in a disposable checkout. The factory's editable install expects its sibling engine checkout.

`factory vault merge --dry-run` validates the additions sidecar and lists IDs for the production editor. Add new source stills through factory/assets/vault_additions.json with franchise, native domain, dimensions, hashes, source URL, and provenance. Keep source authorization separate from a matching dHash. Generated or edited pixels require an explicit recipe and expected SHA-256. Never assign generated imagery a source still's identity.

Run `factory images search "sasuke rinnegan night close angry"` for ranked candidates. The index includes vault tags, whitelist labels, release usage, inventories, scene references and dHash clusters. The offline labeling queue under .cache/factory records missing facts. Use `factory images sheet PACKAGE/segments/s1` to rebuild review media under .cache/factory/review/PACKAGE_NAME-PATH_HASH. The package's reports/media_hashes.json records expected hashes for six JPGs and two PNGs. Use matching image-library and font versions for identical binaries.

## Providers and approval

providers.toml enables only manual, at zero price and zero run/month budgets. A provider implements generate_text, tag_image, generate_image and cost_estimate. This distribution includes no paid client. The SQLite ledger reserves a maximum before a call and reconciles it with actual cost; failed reservations count against the cap until reconciled. A future paid adapter must bind a maximum on the provider side, record units and actual cost, and obtain explicit owner enablement. Manual image generation raises an error.

The first approval freezes the written direction and premise. The second records approval of the validated draft. The local review desk accepts edits to manual JSON answers, can request a revision, displays the plans and proof, and offers an approved ZIP. Generation and validation use native engine modules in a disposable checkout. The example's recorded approvals represent a Codex-operated demo. They confer no approval to spend on audio or release an episode.

## Recovery

An incomplete draft can be regenerated with its approved direction and edited manual answer. Resolve story problems in the answer and record why. If approved inputs change, start a new package directory. Export and install verify all file hashes and require the approved state. Use a new scratch prefix for a second install. The ZIP excludes the preview binaries; the media recipe rebuilds them by reference.

To replay the pilot, run `python -m factory.examples.replay /tmp/fresh-parent/silent-alarm` then export it. This explicitly replays the recorded demo events. For a fresh editorial decision, use review in the CLI or local UI.

## Extending franchise support

The current compiler targets anime_naruto / naruto with format whatif. A new franchise requires its native registry, domain gate, cast and pronunciation rules, reviewed source inventory, age and power continuity, and a matching native preflight fixture. Extend the schema, selection policy and acceptance tests together. The current Naruto compiler does not accept another franchise's source images.

Once an installed project is voiced, run `factory chapters PROJECT_ID` to read its actual build/copycat/PROJECT_ID/audio/timing.json card times. Before voicing this command uses copycat.mapper.estimate_timing and explicitly marks the result estimated. It writes only to stdout, preserving the approved package.
