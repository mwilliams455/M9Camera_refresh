# M9Cam 3.94: the save-issue dialog says why

At 15:54 an M9 colour photograph showed "A RAW was saved, but its Leica look could not be
embedded." Diagnostics were off, so no sidecar was written, and the reason (recorded only in
the PRIMARY sidecar's `dngProfile1A.reason` and Android's system log) was lost.

From 3.94 the save-issue dialog, and the save notification, add the reason under each
message when the save path knew it, with diagnostics on or off. For example:

> A RAW was saved, but its Leica look could not be embedded. …
>
> Reason: IllegalStateException: DNG tone fit did not converge within colour tolerance

## Changes

- **`M9SaveStatus`** (SAVEREASON394): `Ticket.reason(issue, text)` records why a photograph
  has an issue, before it completes or fails. A reason for an issue the photograph does not
  end with is dropped. For each issue the latest photograph with it decides the reason, so an
  older photograph's reason is never shown for a newer failure. Acknowledging the issues clears
  the reasons, as it clears the issues. `describe` makes one readable line: package names are
  dropped, white space is collapsed and the text is capped at 300 characters.
- **`M9SaveFeedback.details`**: "Reason: …" under each message that has one.
- **M9 colour** (`M9PrimaryRenderQueue`): the Leica look's own failure (the profile report's
  `reason`, or the exception if the profile step threw), and the save error for a missing JPEG,
  DNG or gallery announcement; the exception when processing fails.
- **M10-R** (`M10RSaveJob`): the M10-R look's failure, and the exception when the JPEG or the
  photograph fails.
- **Monochrom** (`MonoSaveQueue`): a JPEG finalization error, why the linear DNG is missing
  (not written, no destination, or not published within 60 s), and the exception when
  processing fails.

## Unchanged

- Every photograph, file and sidecar. The dialog's messages are as before; an issue with no
  known reason shows exactly the 3.93 text.

## Verification

Run `python3 scripts/ci/prepare_394.py DEST` to reconstruct the app.

- `M9SaveReasonTest` (6): a Leica look failure shows its reason; a reason for an issue the
  photograph does not have is dropped; without a reason the message is the 3.93 text; the
  latest photograph decides an issue's reason and acknowledging clears it; a failed photograph
  keeps its processing reason; `describe` gives one readable line.
- `M9BracketTest`, `ProfileCaptureTest` and `M10RRawSaveTest` pass unchanged.
- Golden render: pixel hashes as in 3.93.

## Still needs a device

- When "A RAW was saved, but its Leica look could not be embedded" appears again, the dialog
  shows a reason.
