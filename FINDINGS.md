# Horn behaviour found by tdcli (row 207, worker w207a, 2026-12-06)

Each item was seen against a live dev node (`/tmp/horn-target/node/debug/horn-node`, built 2026-12-06 11:23) with TDLib 1.8.68.
Nothing was fixed in Horn. The coordinator copies the rows to `docs/review/tdcli-findings.md`; ids continue after TC-21.
Status: `open` (seen, not examined), `TDLib, not Horn` (TDLib itself drops or limits it).

| Id | Finding | Reproducing script | Real Telegram would | Status |
|---|---|---|---|---|
| TC-22 | `canTransferOwnership` (`channel canowner`) answers `400 PEER_ID_INVALID`. TDLib sends `channels.editCreator` with an empty channel, an empty user and an empty password check, and reads the answer `PASSWORD_MISSING`, `PASSWORD_TOO_FRESH_x`, `SESSION_TOO_FRESH_x` (or ok) as the result of the check. Any other error makes TDLib fail the request. | `tests/t73_channel_settings.tdcli` (`channel canowner`, expects the error) | answer one of the password or session results, so TDLib can tell the user why a transfer is not possible yet | open |
| TC-23 | `preliminaryUploadFile` (`uploadfile PATH`): every `upload.saveFilePart` is answered `boolTrue` (seen in the node call log) and TDLib reports `uploaded_size == size`, but `remote.is_uploading_completed` stays false and `remote.id` stays empty, so a client waiting for the flag waits for ever. `uploadfile` therefore stops when the uploaded size equals the size. | `tests/t76_files_saved.tdcli` (`uploadfile tests/data/note.txt`) | answer the same to the parts; whether real TDLib sets the flag for a file that no message has used yet was not checked, so this may be TDLib | open (probably TDLib, not Horn) |
| TC-24 | `searchSavedMessages` with a tag (`saved search --tag EMOJI`) finds nothing although `saved tags` counts one message with that tag. `messages.search` with `saved_reaction` or `saved_peer_id` is mapped to `unsupported_scope` in `horn-messaging/src/tlmap.rs`, so a search in one Saved Messages topic or by tag is empty. | `tests/t76_files_saved.tdcli` (`saved search --tag`, expects `0 match(es)`) | return the messages of that tag or topic | open (known limitation in the source, not a missing-answer bug) |
| TC-25 | After `setChatAvailableReactions` (`chatreactions CHAT 👍`) another member's TDLib never learns of it: no `updateChatAvailableReactions` arrives (3 s waited, basic group and supergroup) and `availablereactions` still lists all twelve reactions. The server enforces the change: a reaction outside the list answers `400 REACTION_INVALID`. | `tests/t78_chat_effects.tdcli` (the member's `react ❤` answers `REACTION_INVALID`); the missing update was seen in an exploratory run | push an update (or a changed full chat) to the members so clients stop offering reactions that are refused | open |
| TC-26 | `getChatAvailableMessageSenders` (`sendas CHAT`) lists nobody for the owner of a supergroup and of a channel (`channels.getSendAs` empty). | `tests/t71_message_info.tdcli` (`sendas $SG`, expects `0 sender(s)`) | list at least the account itself, and the group or channel when the administrator may post anonymously (not checked for a plain supergroup) | open (low confidence) |

Not a Horn fault, checked while testing (no TC row):

* `pollopt add` answers `MESSAGE_ID_INVALID`: TDLib 1.8.68 has no field to create a poll that allows added options, so the
  `can_add_option` flag is never set from tdcli.
* `channel joinrequest` on a private supergroup: `CHAT_PUBLIC_REQUIRED`; `channel antispam` on a small group: refused by TDLib
  ("The supergroup is too small"); `channel usernames CHAT toggle NAME`: "Wrong username specified" for a non-collectible name.
* `savedgifs add` of an animation you sent: "Can save only sent animations", because an MP4 sent as animation arrives as a video (TC-15).
* `contact share USER`: `CONTACT_REQ_MISSING` (the user has not asked for your number).
* `botcanwrite BOT`: 404 until `botcanwrite BOT allow` (TDLib's documented answer).
* `protect CHAT on` does work for the other member (`can_be_copied=no`, forward refused); TC-14 concerned the per-message `--protect`.
* TDLib needs the chat list loaded before `pinchat` and `pinchat reorder` ("Pinned chats must be loaded first"): run `chats` first.
* `topic reorder` with the order the pins already have: `PINNED_TOPIC_NOT_MODIFIED`.
* `searchChatsOnServer` finds none of the account's own chats or public channels (only `searchPublicChats` does); consistent with how
  TDLib uses `contacts.search`, so no row.
