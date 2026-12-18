# Horn behaviour found by tdcli (row 207, worker w207a, 2026-12-06)

Each item was seen against a live dev node (`/tmp/horn-target/node/debug/horn-node`, built 2026-12-06 11:23) with TDLib 1.8.68.
Nothing was fixed in Horn. The coordinator copies the rows to `docs/review/tdcli-findings.md`; ids continue after TC-21.
Status: `open` (seen, not examined), `TDLib, not Horn` (TDLib itself drops or limits it).

| Id | Finding | Reproducing script | Real Telegram would | Status |
|---|---|---|---|---|
| TC-22 | `canTransferOwnership` (`channel canowner`) answers `400 PEER_ID_INVALID`. TDLib sends `channels.editCreator` with an empty channel, an empty user and an empty password check, and reads the answer `PASSWORD_MISSING`, `PASSWORD_TOO_FRESH_x`, `SESSION_TOO_FRESH_x` (or ok) as the result of the check. Any other error makes TDLib fail the request. | `tests/t73_channel_settings.tdcli` (`channel canowner`, expects the error) | answer one of the password or session results, so TDLib can tell the user why a transfer is not possible yet | **FIXED** (row 264 part 1, w264a, TF-17; `channel canowner` answers `passwordneeded`; t73 expects it) |
| TC-23 | `preliminaryUploadFile` (`uploadfile PATH`): every `upload.saveFilePart` is answered `boolTrue` (seen in the node call log) and TDLib reports `uploaded_size == size`, but `remote.is_uploading_completed` stays false and `remote.id` stays empty, so a client waiting for the flag waits for ever. `uploadfile` therefore stops when the uploaded size equals the size. | `tests/t76_files_saved.tdcli` (`uploadfile tests/data/note.txt`) | answer the same to the parts; whether real TDLib sets the flag for a file that no message has used yet was not checked, so this may be TDLib | **BY DESIGN** (TDLib, TF-19: `is_uploading_completed` is `!persistent_file_id.empty()`; a preliminary upload has no full remote file for any server; t76 asserts `uploaded=size`) |
| TC-24 | `searchSavedMessages` with a tag (`saved search --tag EMOJI`) finds nothing although `saved tags` counts one message with that tag. `messages.search` with `saved_reaction` or `saved_peer_id` is mapped to `unsupported_scope` in `horn-messaging/src/tlmap.rs`, so a search in one Saved Messages topic or by tag is empty. | `tests/t76_files_saved.tdcli` (`saved search --tag`, expects `0 match(es)`) | return the messages of that tag or topic | **FIXED** (row 264 part 1, w264a, TF-18; `saved search --tag` finds the tagged message; t76 expects `1 match(es)`) |
| TC-25 | After `setChatAvailableReactions` (`chatreactions CHAT 👍`) another member's TDLib never learns of it: no `updateChatAvailableReactions` arrives (3 s waited, basic group and supergroup) and `availablereactions` still lists all twelve reactions. The server enforces the change: a reaction outside the list answers `400 REACTION_INVALID`. | `tests/t78_chat_effects.tdcli` (the member's `react ❤` answers `REACTION_INVALID`); the missing update was seen in an exploratory run | push an update (or a changed full chat) to the members so clients stop offering reactions that are refused | **BY DESIGN** (TDLib, TF-19: it learns the list only from the full chat, which it reloads for an OPEN chat; t78 opens the chat first and sees the change within 3 s) |
| TC-26 | `getChatAvailableMessageSenders` (`sendas CHAT`) lists nobody for the owner of a supergroup and of a channel (`channels.getSendAs` empty). | `tests/t71_message_info.tdcli` (`sendas $SG`, expects `0 sender(s)`) | list at least the account itself, and the group or channel when the administrator may post anonymously (not checked for a plain supergroup) | **BY DESIGN** (TDLib, TF-19: it does not call `channels.getSendAs`; it lists the default sender and the account's public channels; t71 keeps `0 sender(s)`) |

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

# Horn behaviour found by tdcli (row 263, worker w263a, 2026-12-17)

Seen against a live dev node built from the Horn tree at `c0666fac` (row 261 merged, `sticker_assets` off by default, so the
scripts set it) with TDLib 1.8.68. Nothing was fixed in Horn. Ids continue after TC-26. Side: `server` (Horn), `client`
(tdcli). Severity: high (a feature is dead), medium (a feature works wrongly or a client cannot use it), low (cosmetic,
rare or known).

| Id | Side | Sev | Finding | Reproduce | Real Telegram would | Status |
|---|---|---|---|---|---|---|
| TC-27 | client | medium | `block` and `unblock` sent `toggleMessageSenderIsBlocked`, which TDLib 1.8.68 does not have: `Unknown class "toggleMessageSenderIsBlocked"`. The commands have been dead since the row 207 TDLib. FIXED in this run: `setMessageSenderBlockList` (block list main, or null). | `tests/t79_sender_chat_invite.tdcli` (`block $BID`) | n/a | FIXED in row 263 (client) |
| TC-28 | client | low | The `~ draft chat=... ` update line printed `<none>`: TDLib 1.8.68 keeps the draft in `draft_message.content` (`draftMessageContentText`), the formatter read the old `input_message_text`. FIXED. | `tests/t81_link_preview.tdcli` (`draft ...`, then `wait draft with a link`) | n/a | FIXED in row 263 (client) |
| TC-29 | server | medium | `searchStickerSet NAME` finds none of Horn's own special sets: TDLib sends the short name in lower case (`horntopicicons`, `horndice`, `animatedemojies`) and `messages.getStickerSet` with `inputStickerSetShortName` compares it exactly (`horn-settings/src/stickers.rs`, `find`: `e.short_name == x.short_name`), so only `emojies` (already lower case) answers; the others get `400 STICKERSET_INVALID`. Short names are not case sensitive on Telegram. A set found by id works. | `tests/t80_special_stickers.tdcli` (`stickerset HornTopicIcons`, expects the error) | compare the names without case | **FIXED** (row 264 part 2, w264b, TCF2-1; `stickerset HornTopicIcons` finds the set; t80) |
| TC-30 | server | low | The test-DC alias set `emojies` (id ...954) holds the stickers of `AnimatedEmojies`: every sticker's `set_id` is ...983, not the id of the set that was asked for. | `stickerset emojies` (after `animatedemoji`) | each sticker names its own set | **FIXED** (row 264 part 2, TCF2-2; every sticker of `emojies` names `emojies`; t80) |
| TC-31 | server | low | After B blocks a channel as a sender chat (`block --chat CHANNEL`), a new post of the channel still reaches B live as a copy in the discussion group and stays in B's history (TDLib keeps what the push gave it). Known limit of row 250 (SBC-5: no live push filter, no unread count, no `getReplies`). `blocked` and `~ chat-block-list` are right. | `tests/t79_sender_chat_invite.tdcli` (`send $CH news two` after the block) | not deliver the copy to a blocker | OPEN, known SBC-5 limit (owner question) |
| TC-32 | server | medium | A bot cannot learn the id of an ephemeral message: `sendEphemeralMessage` answers a message with `ephemeral_message_id: 0` and the receiver's copy has `ephemeral_message_id: 0` too, while `editEphemeralMessage` and `deleteEphemeralMessage` need it. The node numbers them from 1 (guessing 1 and then 2 worked), so a real bot has no way to edit or delete its own ephemeral message. | `tests/t85_ephemeral_welcome.tdcli` (`ephemeral edit ... 1`) | return the ephemeral id on the sent message | **BY DESIGN** (TDLib, TCF2-4: the id comes in `updateMessageSendSucceeded` for the bot; t85 reads it with `raw on`) |
| TC-33 | server | medium | TC-25 still reproduces and is now visible with the new update line: after `chatreactions CHAT 👍` (basic group and supergroup) the other member gets only the first `~ chat-reactions chat=... all` when the chat loads and no `updateChatAvailableReactions` for the change. (`chat-protected`, `chat-permissions` and the block list do arrive.) | `updates more` as the member, then `chatreactions G 👍`, then `as B wait chat-reactions` | push the change | **BY DESIGN** (same as TC-25, TF-19, TCF2: the change is seen when the chat is open; t78) |
| TC-34 | server | low | `autodelete CHAT 86400` in a basic group: the member gets the service message `* auto-delete set to 86400 s` but no `updateChatMessageAutoDeleteTime` (low confidence: TDLib may derive the value from the message on its own). | `updates more` as the member, `autodelete $G 86400`, nothing prints as `chat-autodelete` | push the change | **FIXED** (row 264 part 2, TCF2-3: `updatePeerHistoryTTL` to members; `chat-autodelete` line) |
| TC-35 | server | low | Welcome messages (row 108): after `welcome G clear` TDLib prints the empty list and then, later, an older list (`~ welcome-messages chat=... 2: 2=one | 3=two`) from the quick adds before it, so the last update is stale. Probably the order of the node's pushes (low confidence). | `tests/t85_ephemeral_welcome.tdcli` (`add`, `add`, `clear` without a pause) | deliver the updates in order | **BY DESIGN** (TDLib client race, TCF2-5; t85 pauses before `clear`) |

Re-checked, unchanged: TC-22 (`channel canowner` answers `PEER_ID_INVALID`), TC-23 (`uploadfile` never reports
`is_uploading_completed`), TC-24 (`saved search --tag` finds nothing), TC-26 (`sendas` lists nobody for a supergroup owner:
TDLib then refuses `sendas CHAT SELF` itself with "Can't change message sender in the chat"), each by its row 207 script
(`t73`, `t76`, `t71`, `t78`), which still pass with the same expectations.

Checked and fine (no row): the position of the newest message and of an older one (row 228), the reply header and `replied`
(row 233), the stop of a live location (row 247), poll fields in a channel and their refusal in a supergroup by TDLib (row 237),
a link preview with a link the sender chose, forced large or small, above the text, removed by an edit (rows 210 and 230),
paid media for the sender and the preview for a subscriber (row 192), the plain invite link (row 251: a new link each time),
guest queries, managed bots, verification, request-users and request-chat buttons with prepared buttons, a per-user menu button
(row 255), the qts updates of a bot's session (reaction, join request, poll answer, member), the dice and the special sticker
sets with `sticker_assets` on.
