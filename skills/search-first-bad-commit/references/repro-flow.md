# Recording the repro flow

Used by `search-first-bad-commit` in Setup 4, and whenever a replay breaks at some commit and the flow needs fixing. Load `argent-create-e2e` for the recording mechanics; these are the rules specific to bisecting. Each one comes from a real run that gave wrong verdicts without it.

- **Shape.** The flow starts with a launch (record it with `restart-app`) and an `await` for `home_screen_element`, and ends on the screen where GOOD vs BAD shows. Don't record the GOOD/BAD judgement itself as a check; Step E judges the final screen.
- **Login.** Under `app_state = fresh`, include login, with credentials as `{{secret:NAME}}`.
- **Selectors must exist across the whole range**, not just at `bad_commit`. Prefer ids over visible text, and no coordinates, since the UI shifts between commits. If `good_commit` is known, check each selector string exists there: `git grep -n '<text or id>' <good_commit> -- <app_src_dir>`.
- **Match one element.** Hidden or duplicate text (off-screen tabs, accessibility labels) can satisfy a check meant for something else. Match on id, or role + text, and use `visible` rather than `exists`.
- **Scrolling.** `scroll-to` stops as soon as the target's edge shows, which can leave it partly off-screen and untappable. Scroll to the element *after* the target (e.g. the next section), then act on the target.
- **Ads and other pre-roll.** Where content can be preceded by an ad or interstitial, wait it out, then gate on an element only the real content shows before acting.
- **Prove the precondition.** For "nothing happens" bugs (a tap that does nothing, a player that won't undock), BAD looks exactly like the flow never reaching the right state. Right before the final step, `assert` the precondition (e.g. the player is docked). A failure there means the flow broke at this commit, not that the commit is BAD.
- **Pop-up guards.** For each screen in the state file's `known_popups` (cast/device-picker sheets, permission or rating prompts), add a `when:` guard at the points where it can appear:
  ```yaml
  - when: { visible: { text: <popup text> } }
    steps:
      - tap: { text: <dismiss button> }
  ```
  Guards are for interstitials only; never put a required check inside `when:`.
