# GStore video comments

Draft 0.1 · Public GitHub repository · Protocol v1

A community maintains one public repository. A registered video subject has one canonical GitHub issue. Each comment belongs to the GitHub account that wrote it. A browser, a GitHub CLI client and a purpose-built player can all participate in the same conversation.

The repository stores identifiers, mappings and community writing. Clients supply playback, titles, artwork and optional metadata. No video files, account database, shared client credential or dedicated application server are required.

## 1. What gets a thread?

A **work** is a movie, series or episode. A **release** is a specific upload or catalog entry. A review of a movie belongs on the work. A note about a missing subtitle at 12:34 belongs on the release. Clients may show related threads together with their sources clearly labeled. They must never silently cross-post.

| Subject | Canonical issue title | Scope |
| --- | --- | --- |
| Movie | `imdb:tt0137523` | Fight Club, across editions |
| TV series | `imdb:tt0903747` | Breaking Bad, whole series |
| TV episode | `imdb:tt0959621` | Breaking Bad, pilot |
| Bilibili upload | `bili:BV17x411w7KC` | Whole submission |
| Bilibili part | `bili:BV17x411w7KC:cid:279786` | One part, illustrative CID |
| DMM video | `dmm:cid:demo00123` | One catalog entry, synthetic example |

Use a title's own IMDb identifier for an episode. Season and episode numbers are display metadata because catalogs can order episodes differently. A series and its episodes have independent threads. Season-only threads and works without an IMDb ID are outside v1. Clients must offer a direct link to the appropriate thread when they know its ID.

### Input and normalization

Canonical keys are ASCII. Match the **entire** string against one of these patterns, using ASCII character classes. Trim surrounding whitespace from user input before parsing. Never trim or case-fold stored keys.

| Namespace | Accepted v1 pattern |
| --- | --- |
| IMDb | `imdb:tt[0-9]{7,12}` |
| Bilibili | `bili:BV[0-9A-Za-z]{10}(:cid:[1-9][0-9]{0,19})?` |
| DMM | `dmm:cid:[A-Za-z0-9][A-Za-z0-9_-]{0,127}` |

These are protocol limits. A matching string alone cannot establish that a video exists. Reject all-zero IMDb numbers. Preserve IMDb leading zeros and the exact case of BV and DMM IDs. A client may accept bare `tt…` and `BV…` inputs or parse known provider URLs locally. Display the resulting key and scope before submission. Discard tracking parameters and never submit cookies, tokens or signed playback URLs.

- For Bilibili, extract the BV identifier from the video path. A page number such as `?p=2` is a position. Resolve it to the part's CID using available player metadata before selecting a part thread. If unavailable, offer the whole upload explicitly. Resolve legacy AV numbers to BV before registration.
- For DMM, use the video listing's exact content ID (`cid` or `content_id`). A printed or user-entered code such as `DEMO-123` is a **lookup alias**. Never infer the CID by deleting punctuation, padding digits or dropping a studio prefix. If there is no verified match, request the listing ID. If several editions match, show a chooser.
- Store alternate work identifiers such as `tmdb:movie:550` as reviewed aliases only. An upload of a film is related to the film, never an alias for it.

## 2. Reading and writing

1. Resolve the subject locally. Check the repository-specific cache and then the index in section 4.
2. For a hit, fetch `GET /repos/{owner}/{repo}/issues/{number}/comments?per_page=100`. Follow GitHub's pagination links. Use the comment ID for deduplication and the GitHub permalink for sharing.
3. For a confirmed miss, show **No thread yet** and a **Request thread** action. Browsing never creates an issue. Keep any draft comment locally until the thread exists.
4. Let the user open the issue on GitHub to comment, edit, delete or react. A desktop client may also use the user's existing authenticated GitHub CLI session. Public reads need no login. In-app writes require user authorization. Never ask users to share a token with the community.
5. Display GitHub's current author, edit state and body. Render Markdown safely, disable arbitrary HTML and avoid automatic remote embeds. Revalidate visible pages and periodically reconcile cached pages to remove deleted comments. Show stale data as offline.

Plain Markdown is a valid comment. A client may recognize this optional first line, followed by a blank line and ordinary Markdown.

```text
[01:02:03] [spoiler]

The subtitle here changes the meaning of the scene.
```

The timestamp and spoiler marker may appear independently, in that order. Time is elapsed HH:MM:SS with two or more hour digits and minutes and seconds from 00 to 59. Seek only on a matching, known playback timeline. On multipart uploads use a part thread for seeking. Treat unknown syntax as text. Spoiler hiding is a client convenience. GitHub displays the original text publicly.

## 3. Registration and enforcement

Use a registration issue form so anyone with a GitHub account can propose a subject. A plain issue with the same fields is equally valid. The request title is `[register] imdb:tt0959621`. Its body supplies the kind, an optional parent key and a public provider reference for review. No comment text is required.

The **canonical issue** is separate. A maintainer or authorized repository bot creates it with the exact key as its title and the maintainer-controlled label `canonical`. This keeps ordinary requesters from renaming or closing the discussion. Keep it unlocked for comments. The first fenced JSON block in its body contains the registration record.

```json
{
  "version": 1,
  "key": "imdb:tt0959621",
  "kind": "episode",
  "parent": "imdb:tt0903747"
}
```

Allowed kinds are `movie`, `series`, `episode`, `upload`, `part` and `release`. Require an IMDb series parent for episodes and the matching BV upload parent for parts. Other kinds omit parent. A parent key need not have an active thread. Validate that the kind matches the namespace. Reject self-parenting and conflicting metadata.

### Repository workflow

Use GitHub Actions for validation of registry contributions and publication of the versioned index. Maintainers can run the same checks locally. No workflow is required to read or post comments.

1. Parse untrusted submissions as data. Validate syntax, kind and parent. Check provider evidence or route uncertain entries to community review. Never execute submitted text or fetch arbitrary submitted URLs.
2. Look up the key in the latest accepted registry. If present, link the requester to the existing issue and close the request as a duplicate.
3. Serialize publication. Recheck the latest branch head inside the writer. Reuse any verified, unpublished canonical issue for the same key after a failed attempt. Create a new thread only if none exists.
4. Validate the target repository, issue author, label, title and registration record. Reject pull requests masquerading as issues. Publish the mapping and approved aliases in one commit. Use a protected branch and a reviewed pull request or an authorized publisher. Retry conflicting updates against the new head.
5. After publication, reply to the request with the canonical link and close it. The requester posts their own comment directly on the thread.

Only a published mapping makes a thread official. GitHub permits arbitrary submissions and cannot atomically create an issue and commit an index entry. If two threads appear, preserve the published mapping. If neither is published, choose the lowest valid issue number. Link the duplicate to the winner and close it. Preserve existing comments and their authorship. Never copy them under a bot identity.

Run validation with read-only permissions on untrusted contributions. Give only the trusted publishing step the necessary write permissions. Use trusted code from the default branch. A scheduled or manual audit must retry stranded requests and flag orphaned issues, title changes, missing targets and duplicate keys. A canceled workflow is never proof of rejection.

## 4. Deterministic lookup

Use a single layout for numeric and opaque IDs. Compute SHA-256 over the exact UTF-8 key without a newline. Encode as lowercase hex. Use the first two digits as the directory and the next two as the filename. Read the **full key** inside that file. Shared prefixes are expected.

| Key | Path |
| --- | --- |
| `imdb:tt0137523` | `index/v1/7d/83.json` |
| `bili:BV17x411w7KC` | `index/v1/b2/d9.json` |

Example Git file at `index/v1/7d/83.json` with an illustrative issue number

```json
{
  "imdb:tt0137523": 1024
}
```

Each file is a UTF-8 JSON object with unique, lexically sorted keys and positive integer issue numbers. Create a file only for its first registration. There are at most 256 directories with 256 files each. An implementation must reject duplicate JSON keys, wrong paths and unapproved remappings.

Fetch one known path directly, without listing directories or using issue search.

```http
GET /repos/{owner}/{repo}/contents/index/v1/7d/83.json?ref=main
Accept: application/vnd.github.raw+json
```

Use the configured registry branch in place of `main`. A cold lookup takes one index request plus one request per comment page. A cached mapping skips the index request. Cache by repository, protocol version and key. Use ETags where available. Suggested defaults are one day for positive mappings and five minutes for misses. Invalidate misses after registration.

A missing key in a valid shard is a miss. A missing shard is a provisional miss only if the repository and branch are known to be accessible. Treat authentication errors, throttling, malformed responses and network failures as unknown. Never create a registration automatically on failure. Anonymous GitHub REST access is generally limited to 60 requests per hour per IP, so fetch on demand and honor retry headers.

### Optional aliases

Hash an alias the same way under `aliases/v1/`. Store a sorted array of canonical keys as its value. For printed DMM codes accept ASCII letters, digits, underscores and hyphens, uppercase the letters and preserve punctuation and zeros. For example, the synthetic lookup `dmm:code:DEMO-123` might return `["dmm:cid:demo00123"]`. An alias must point directly to canonical keys. No chains. Multiple targets require user selection. Aliases add one lookup and require reviewed evidence in Git.

## 5. Governance and recovery

- Maintainers publish community rules, document moderation decisions and accept corrections through reviewed changes. Users can edit or remove their own comments. A closed issue may still receive comments. Lock only when restricting participation is intended.
- A removed video does not free its key for reuse. Keep the historical thread unless moderation requires removal. For a missing issue, show unavailable and request review. Never silently assign a new thread.
- Git history preserves accepted mappings and alias decisions. Canonical issue records can help reconstruct lost shards. A Git clone does not include issue comments. Treat community migration and comment export as separate operations.
- Protocol changes that alter key interpretation or paths require a new version. Readers must not silently reinterpret v1 keys.

## 6. Acceptance checks

| Test | Expected result |
| --- | --- |
| Open an unregistered video repeatedly | No write or workflow |
| Submit the same key concurrently | One published target, both requests link to it |
| Edit a request title after acceptance | Canonical mapping unchanged |
| Restart after issue creation but before commit | Reuse the verified issue |
| Open an episode and its series | Separate threads |
| Reorder Bilibili pages while preserving CIDs | Part comments follow the CID |
| Supply a DMM code with two editions | Explicit selection, no inferred CID |
| Receive HTTP 429 during lookup | Back off and retain the draft |
| Post ordinary Markdown through GitHub | Visible in every conforming client |

## References

- [IMDb title and episode identifiers](https://developer.imdb.com/non-commercial-datasets/)
- [Bilibili submission and part identifiers, community documentation](https://bilibili-cli.tamnd.com/guides/videos/)
- [DMM SDK product fields](https://github.com/dmmlabo/dmm-go-sdk/blob/master/docs/product.md)
- [GitHub issue editing](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/editing-an-issue) and [issue comments API](https://docs.github.com/en/rest/issues/comments)
- [Repository contents API](https://docs.github.com/en/rest/repos/contents) and [REST rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)
- [Workflow concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
