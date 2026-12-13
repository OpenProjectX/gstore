# GStore

Discuss a movie, series, episode, Bilibili upload or DMM release with your GitHub account. Each registered subject has a dedicated issue. Comments are public.

[Browse threads](https://github.com/OpenProjectX/gstore/issues?q=is%3Aissue+label%3Acanonical) · [Request a thread](https://github.com/OpenProjectX/gstore/issues/new?template=register.yml) · [Protocol](SPEC.md)

For Fight Club, enter `[register] imdb:tt0137523` as the request title, select **movie**, leave Parent blank and supply the public IMDb link. The bot links existing threads or asks for review. Post your comment on the linked thread. An optional first line such as `[00:12:34] [spoiler]` helps compatible players.

## Maintainers

Check the public reference, kind and parent against the identifier before adding the **reviewed** label. Only trusted reviewers should have triage or higher access. To retry after editing, remove and reapply the label. For an interrupted publication, rerun the labeled event. Check open requests and the **pending-publication** label for unfinished registrations.

The workflow uses the default GitHub token on main. It requires issue and contents write permissions and the labels **canonical**, **pending-publication** and **reviewed**. Run `python3 -m unittest -v` with Python 3.11+ to check the registry. Clients can resolve the exact file path with `registry.shard(key)`.

The current workflow handles canonical registrations. Alternate identifiers, moderation and periodic audits are manual. The protocol describes additional client behavior.
