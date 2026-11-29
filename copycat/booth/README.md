# Voice Casting Booth

A one-page picker where the channel owner listens to audition clips and chooses the cast.

- Published page: https://claude.ai/artifact/EHdR9FMnw9nNYeq6U36jAS
- Choices are stored in the page's database, collection `picks`, one document per role:
  `{role, voice_id, title, source ("candidate" or "custom"), tags, note, updated_at}`.
- To apply choices: read `picks`, then for each role with a `voice_id` run
  `python -m copycat.cast_director --franchise naruto --pick ROLE=<voice_id>`
  (this pins the voice), rebuild the audio with `python -m copycat.audio_drama <project>`,
  and re-render. `tags` and `note` on a role with no `voice_id` describe what was wrong
  with every candidate: use them to search for better ones.

## Rebuilding it for a new cast

1. Run the auditions (`python -m copycat.audition ...`) so `build/copycat/<franchise>-auditions/audition_full.json` exists.
2. For each role take the current pick first, then the next candidates (12 per role), join each
   candidate's two audition clips into one mono 64 kb/s MP3 at -16 LUFS under `audio/<role>_<nn>.mp3`.
3. Fill `__VOICE_DATA__` in `voice_casting_booth.template.html` with
   `{"roles":[{"role","who","lines":[..],"candidates":[{"id","title","tags","file","used"}]}]}`
   (escape `<` as `\u003c`) and publish the page with the audio files beside it and the
   `db` capability.
