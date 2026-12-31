# tdcli gap list (row 207, 2026-12-06)

Scope: TDLib 1.8.68 as patched (`td/generate/scheme/td_api.tl`, read only), requests that a feature Horn serves can reach (method table
`docs/design/39-method-table.json`, `mvp_tier` Native, release I-1; every I-5, I-6, `never` and Refused item is left out: stories,
scheduled messages, sticker sets, business, payments, gifts, calls, wallet, passkeys, web login, boosts, statistics, translate,
transcribe). "Gap" means no dedicated tdcli command before this branch (only `call TYPE {...}`), or a command that lacks an option a
user needs. Column Command is the name chosen; Status is `built` (a command and a test), `skipped` with the reason, or `plumbing`
(not worth a command: local helper, update plumbing or something `call` is good enough for).

The 1.8.68 `td_api.tl` has 1065 requests; 189 had a command or were used inside one. About 876 were never sent by tdcli; most of
them belong to features outside the scope above (stories, business, gifts, calls, wallet, stickers, payments, passport, tests).
The lines below are the in-scope gaps: 107 rows that were built (about 150 requests, 57 new commands and about 50 new subcommands or
options of old ones) and the rows marked skipped or plumbing with their reason. The Method column names the method table row.

| TDLib request | Area | Method (table) | Command | Status |
|---|---|---|---|---|
| sendMessage topic_id (forum topic) | messages | messages.sendMessage | `send|reply|send* --topic ID` | built |
| sendChatAction (other actions, topic) | messages | messages.setTyping | `typing CHAT [ACTION]` | built |
| setChatDraftMessage (reply, topic, text options) | drafts | messages.saveDraft | `draft CHAT [--reply ID] [--topic ID] [--md] TEXT` | built |
| clearAllDraftMessages | drafts | messages.clearAllDrafts | `drafts clear` | built |
| getRepliedMessage | messages | messages.getMessages | `replied CHAT MSGID` | built |
| getMessageProperties | messages | (offline) | `props CHAT MSGID` | built |
| getMessageAuthor | messages | channels.getMessageAuthor | `author CHAT MSGID` | built |
| getMessageLinkInfo | messages | channels.getMessages, resolve | `linkinfo URL` | built |
| getChatMessageByDate | messages | messages.getHistory | `bydate CHAT TIME` | built |
| getChatMessagePosition | search | messages.getSearchResultsPositions | `position CHAT MSGID [FILTER]` | built |
| getChatSparseMessagePositions | search | messages.getSearchResultsPositions | `positions CHAT FILTER [N]` | built |
| deleteChatMessagesBySender | messages | channels.deleteParticipantHistory | `purge CHAT --from USER` | built |
| deleteChatMessagesByDate | messages | messages.deleteHistory | `purge CHAT --dates MIN MAX [revoke]` | built |
| getChatAvailableMessageSenders, setChatMessageSender | channels | channels.getSendAs, messages.saveDefaultSendAs | `sendas CHAT [SENDER]` | built |
| addPollOption, deletePollOption | polls | messages.addPollAnswer, deletePollAnswer | `pollopt add|del CHAT MSGID ...` | built |
| inputMessageChecklist, addChecklistTasks, markChecklistTasksAsDone, editMessageChecklist | checklists | messages.sendMedia, appendTodoList, toggleTodoCompleted | `checklist new|add|done|undone|edit` | built (TDLib: Premium only) |
| readAllChatReactions | reactions | messages.readReactions | `readreactions CHAT` | built |
| deleteMessageReactionsFromSender | reactions | messages.deleteParticipantReactions | `delreactions CHAT MSGID USER` | built |
| reportMessageReactions | reactions | messages.reportReaction | `reportreaction CHAT MSGID USER` | built |
| getSavedMessagesTags, setSavedMessagesTagLabel | saved | messages.getSavedReactionTags, updateSavedReactionTag | `saved tags [TOPIC]`, `saved taglabel EMOJI LABEL` | built |
| searchSavedMessages | saved | messages.search (saved) | `saved search QUERY [--topic T]` | built |
| getSavedMessagesTopicMessageByDate | saved | messages.getSavedHistory | `saved bydate TOPIC TIME` | built |
| setPinnedSavedMessagesTopics | saved | messages.reorderPinnedSavedDialogs | `saved reorder TOPIC...` | built |
| searchOutgoingDocumentMessages | search | messages.searchSentMedia | `searchsent QUERY [N]` | built |
| getWebPageInstantView | link previews | messages.getWebPage | `instantview URL` | built |
| searchPublicPosts, getPublicPostSearchLimits | search | channels.searchPosts, checkSearchPostsFlood | `searchposts QUERY [N]` | built |
| searchPublicMessagesByTag | search | channels.searchPosts | `searchtag TAG` | skipped: same method as searchposts; hashtag form not needed |
| searchChats, searchChatsOnServer | chats | contacts.search | `chatsearch QUERY [--server] [--type T]` | built |
| searchRecentlyFoundChats, addRecentlyFoundChat, removeRecentlyFoundChat, clearRecentlyFoundChats | chats | (local) | `recentfound [add|rm|clear|search]` | built |
| removeTopChat | contacts | contacts.resetTopPeerRating | `topchats remove CATEGORY CHAT` | built |
| getChatSimilarChats, getChatSimilarChatCount | channels | channels.getChannelRecommendations | `similar CHAT` | built |
| checkChatUsername | channels | channels.checkUsername | `checkusername NAME [CHAT]` | built |
| getCreatedPublicChats | channels | channels.getAdminedPublicChannels | `mypublic [channels|groups]` | built |
| getSuitableDiscussionChats | channels | channels.getGroupsForDiscussion | `discussion groups` | built |
| getInactiveSupergroupChats | channels | channels.getInactiveChannels | `inactive` | built |
| setChatDiscussionGroup | channels | channels.setDiscussionGroup | `discussion CHAT [GROUP|off]` | built |
| getGroupsInCommon | contacts | messages.getCommonChats | `commongroups USER [N]` | built |
| toggleChatHasProtectedContent | chats | messages.toggleNoForwards | `protect CHAT on|off` | built |
| toggleChatIsTranslatable | chats | messages.togglePeerTranslations | `translatable CHAT on|off` | built |
| setChatAvailableReactions | reactions | messages.setChatAvailableReactions | `chatreactions CHAT all|none|EMOJI...` | built |
| upgradeBasicGroupChatToSupergroupChat | chats | messages.migrateChat | `group upgrade CHAT` | built |
| set/getDefaultMessageAutoDeleteTime | chats | messages.setDefaultHistoryTTL | `defaultttl [SECONDS|off]` | built |
| getChatNotificationSettingsExceptions | notifications | account.getNotifyExceptions | `notify exceptions SCOPE` | built |
| setReactionNotificationSettings | notifications | account.setReactionsNotifySettings | `notify reactions [messages=none|contacts|all] ...` | built |
| setPinnedChats | chats | messages.reorderPinnedDialogs | `pinchat reorder [main|archive] CHAT...` | built |
| removeChatActionBar | chats | messages.hidePeerSettingsBar | `hidebar CHAT` | built |
| getForumTopic, getForumTopicHistory | forums | messages.getForumTopicsByID, getReplies | `topic info|history` | built |
| getForumTopicLink | forums | channels.exportMessageLink | `topic link` | built |
| toggleForumTopicIsPinned, setPinnedForumTopics | forums | messages.updatePinnedForumTopic, reorderPinnedForumTopics | `topic pin|unpin|reorder` | built |
| setForumTopicNotificationSettings | forums | account.updateNotifySettings | `topic notify` | built |
| toggleGeneralForumTopicIsHidden | forums | channels.editForumTopic | `topic hidegeneral on|off` | built |
| readAllForumTopicMentions, readAllForumTopicReactions, unpinAllForumTopicMessages | forums | messages.readMentions, readReactions, unpinAllMessages | `topic readmentions|readreactions|unpinall` | built |
| toggleChatViewAsTopics | forums | channels.toggleViewForumAsMessages | `channel viewastopics CHAT on|off` | built |
| getForumTopicDefaultIcons | forums | (stickers, stub) | `topic icons` | skipped: stub |
| toggleSupergroupSignMessages | channels | channels.toggleSignatures | `channel sign CHAT on|off [names]` | built |
| toggleSupergroupJoinToSendMessages | channels | channels.toggleJoinToSend | `channel jointosend CHAT on|off` | built |
| toggleSupergroupJoinByRequest | channels | channels.toggleJoinRequest | `channel joinrequest CHAT on|off` | built |
| toggleSupergroupIsAllHistoryAvailable | channels | channels.togglePreHistoryHidden | `channel history CHAT visible|hidden` | built |
| toggleSupergroupHasAggressiveAntiSpamEnabled | channels | channels.toggleAntiSpam | `channel antispam CHAT on|off` | built |
| toggleSupergroupIsBroadcastGroup | channels | channels.convertToGigagroup | `channel gigagroup CHAT` | built |
| reportSupergroupSpam, reportSupergroupAntiSpamFalsePositive | channels | channels.reportSpam, reportAntiSpamFalsePositive | `channel reportspam`, `channel notspam` | built |
| toggleSupergroupUsernameIsActive, reorderSupergroupActiveUsernames, disableAllSupergroupUsernames | channels | channels.toggleUsername, reorderUsernames, deactivateAllUsernames | `channel usernames CHAT toggle|reorder|off` | built |
| getChatInviteLinkCounts | channels | messages.getAdminsWithInvites | `channel linkcounts CHAT` | built |
| getChatInviteLinkMembers | channels | messages.getChatInviteImporters | `channel linkmembers CHAT LINK` | built |
| deleteAllRevokedChatInviteLinks | channels | messages.deleteRevokedExportedChatInvites | `channel deleterevoked CHAT [USER]` | built |
| replacePrimaryChatInviteLink | channels | messages.exportChatInvite (legacy_revoke_permanent) | `channel newprimary CHAT` | built |
| canTransferOwnership, getChatOwnerAfterLeaving | channels | account.getPassword, messages.getFutureChatCreatorAfterLeave | `channel canowner`, `channel ownerafter CHAT` | built |
| getRecommendedChatFolders | folders | messages.getSuggestedDialogFilters | `folder suggested` | built |
| toggleChatFolderTags | folders | messages.toggleDialogFilterTags | `folder tags on|off` | built |
| getChatFolderChatCount | folders | (local, getDialogs) | `folder count ID` | built |
| addContact (by user id, share phone) | contacts | contacts.addContact | `contact addid USER FIRST [LAST] [--share]` | built |
| setUserNote | contacts | contacts.updateContactNote | `contact note USER [TEXT]` | built |
| getImportedContactCount, clearImportedContacts | contacts | contacts.getSaved, resetSaved | `contact imported|reset` | built |
| setCloseFriends, getCloseFriends | contacts | contacts.editCloseFriends, getContactIDs | `closefriends [USER...|clear]` | built |
| searchUserByPhoneNumber | contacts | contacts.resolvePhone | `findphone +PHONE` | built |
| sharePhoneNumber | contacts | contacts.acceptContact | `contact share USER` | built |
| getUserLink, searchUserByToken | contacts | contacts.exportContactToken, importContactToken | `contact link`, `contact importlink TOKEN` | built |
| setUserPersonalProfilePhoto, suggestUserProfilePhoto | contacts | photos.uploadContactProfilePhoto | `contact photo USER PATH [--suggest]` | built |
| suggestUserBirthdate | contacts | users.suggestBirthday | `contact suggestbirthday USER DATE` | built |
| get/setArchiveChatListSettings | account | account.get/setGlobalPrivacySettings | `archivesettings [new_unknown=on|off ...]` | built |
| get/setReadDatePrivacySettings | privacy | account.setGlobalPrivacySettings | `privacy readdate [on|off]` | built |
| get/setNewChatPrivacySettings | privacy | account.setGlobalPrivacySettings | `privacy newchats [on|off]` | built |
| getLocalizationTargetInfo, getLanguagePackInfo, getLanguagePackStrings, synchronizeLanguagePack | language | langpack.getLanguages, getLanguage, getStrings, getDifference | `lang list|info|strings|sync` | built |
| getApplicationConfig | app config | help.getAppConfig | `appconfig [KEY]` | built |
| getTimeZones | app config | help.getTimezonesList | `timezones` | built |
| getOption, setOption (any option) | app config | help.getConfig, various | `option NAME [VALUE]` | built |
| getPhoneNumberInfo | app config | help.getCountriesList | `phoneinfo PREFIX` | built |
| registerDevice | account | account.registerDevice | `registerdevice TOKEN` | built |
| get/setAutosaveSettings, clearAutosaveSettingsExceptions | account | account.getAutoSaveSettings, saveAutoSaveSettings, deleteAutoSaveExceptions | `autosave [show|set|clear]` | built |
| setAutoDownloadSettings | account | account.saveAutoDownloadSettings | `autodownload [wifi|mobile|roaming] [on|off]` | built |
| confirmSession | sessions | account.changeAuthorizationSettings | `sessions confirm ID` | built |
| toggleUsernameIsActive, reorderActiveUsernames | profile | account.toggleUsername, reorderUsernames | `usernames [toggle NAME on|off | reorder NAME...]` | built |
| setMainProfileTab | profile | account.setMainProfileTab | `maintab [TAB]` | built |
| getUserProfileAudios, addProfileAudio, removeProfileAudio, isProfileAudio | profile | users.getSavedMusic, account.saveMusic | `music list|add|rm|check` | built |
| setAccentColor, setProfileAccentColor, setChatAccentColor | profile | account.updateColor, channels.updateColor | `color [account|profile|chat CHAT] ID [EMOJI_ID]` | built |
| addSavedAnimation, removeSavedAnimation | files | messages.saveGif | `savedgifs add|rm FILE_ID` | built |
| getFile | files | (local) | `fileinfo FILE_ID` | built |
| cancelDownloadFile | files | upload.getFile | `canceldownload FILE_ID` | built |
| deleteFile | files | (local) | `deletefile FILE_ID` | built |
| getStorageStatistics(Fast), getDatabaseStatistics, optimizeStorage | files | (local) | `storage [fast|db|optimize]` | built |
| getNetworkStatistics, resetNetworkStatistics | files | (local) | `netstats [reset]` | built |
| addFileToDownloads, searchFileDownloads, toggleDownloadIsPaused, toggleAllDownloadsArePaused, removeFileFromDownloads, removeAllFilesFromDownloads | files | upload.getFile | `downloads add|list|pause|resume|remove|clear` | built |
| preliminaryUploadFile, cancelPreliminaryUploadFile | files | upload.saveFilePart, saveBigFilePart | `uploadfile PATH` | built |
| downloadFile (offset, limit, priority, async) | files | upload.getFile | `download FILE_ID [--offset N] [--limit N] [--async]` | built |
| set/getBotName, set/getBotInfoDescription, set/getBotInfoShortDescription | bots | bots.setBotInfo, getBotInfo | `botinfo name|about|description [LANG] [TEXT]` | built |
| setCommands (scope, language), getCommands, deleteCommands | bots | bots.setBotCommands, getBotCommands, resetBotCommands | `botcommands get|set|reset [--scope S] [--lang L]` | built |
| setDefaultGroupAdministratorRights, setDefaultChannelAdministratorRights | bots | bots.setBotGroupDefaultAdminRights, setBotBroadcastDefaultAdminRights | `botrights group|channel RIGHT...` | built |
| getOwnedBots | bots | bots.getAdminedBots | `ownedbots` | built |
| canBotSendMessages, allowBotToSendMessages | bots | bots.canSendMessage, allowSendMessage | `botcanwrite USER [allow]` | built |
| shareUsersWithBot, shareChatWithBot | bots | messages.sendBotRequestedPeer | `sharewithbot` | skipped: needs a request-peer keyboard button the node never sends |
| createBot, getManagedBotToken, setManagedBotAccessSettings | bots | bots.createBot, exportBotToken, editAccessSettings | `managedbot ...` | skipped: managed bots need a parent bot with the manage-bots flag; not examined |
| checkBotUsername | bots | bots.checkUsername | `checkusername --bot NAME` | skipped: same shape as checkusername |
| getMenuButton | bots | bots.getBotMenuButton | (`menu` shows it) | skipped: covered |
| setBotProfilePhoto, addBotSecondaryUsername and the other bot username toggles | bots | bots.* | | skipped: methods not in the table as Native |
| translateText, translateMessageText, recognizeSpeech, summarizeMessage and the AI composers | messages | messages.translateText, transcribeAudio | | skipped: Refused (I-2) |
| sendQuickReplyShortcutMessages and the quick reply and welcome message group | business | | | skipped: business, out of scope |
| getChatScheduledMessages, editMessageSchedulingState | scheduled | | | skipped: out of scope |
| getChatSponsoredMessages and the other ads calls | ads | | | skipped: out of scope |
| getForumTopic... stickers, getStickerSet, searchStickers and the whole sticker set group | stickers | | | skipped: stubs (I-5) |
| getChatStatistics, getMessageStatistics, getStatisticalGraph, boosts | statistics | stats.*, premium.* | | skipped: Stubs and Refused |
| getLoginUrlInfo, getWebAppUrl and the other web app calls | bots | messages.requestWebView | | skipped: Refused |
| createCall, group calls, video chats, live stories | calls | phone.* | | skipped: out of scope |
| getStarTransactions, gifts, premium, giveaways, TON wallet | payments | payments.* | | skipped: out of scope |
| getPassportElement and the other passport calls | passport | account.*SecureValue | | skipped: not served |
| createSecretChat, closeSecretChat | secret chats | | | skipped: out of scope |
| getConnectedWebsites, disconnectWebsite | account | account.getWebAuthorizations | | skipped: Stub (I-2) |
| editProxy, pingProxy, testProxy | proxy | (TDLib only) | | plumbing: nothing reaches the server |
| setNetworkType, setAlarm, addNetworkStatistics, setLogTagVerbosityLevel and the other log calls | plumbing | | | plumbing |
| getMessageFileType, getFileMimeType, getFileExtension, cleanFileName, getJsonValue, getMarkdownText, parseMarkdown, getTextEntities, getCountryFlagEmoji | plumbing | (local, synchronous) | | plumbing |
| getInternalLink, getExternalLinkInfo, getLinkWebBrowserType | links | (local) | | plumbing |
| openChat, closeChat, sendMessageViewMetrics, clickAnimatedEmojiMessage, listenToAudio | plumbing | messages.getMessagesViews | | plumbing: TDLib sends them on its own |
| removeNotification, removeNotificationGroup, processPushNotification | notifications | (local) | | plumbing |
| getBankCardInfo, getCountry, getCountryCode, getCountryFlagEmoji, getPreferredCountryLanguage | app config | (local) | | plumbing |
| acceptTermsOfService, hideSuggestedAction, saveApplicationLogEvent | app config | help.acceptTermsOfService, dismissSuggestion, saveAppLog | | skipped: no user-visible effect to expect |
| resendMessages, addLocalMessage, deleteMessageEphemeralContent | messages | | | plumbing |
| getMessageEmbeddingCode | messages | | | skipped: needs a public channel and a web server |
| setChatClientData, setChatLocation, setChatBackground, setChatTheme, setChatEmojiStatus | chats | stubs | | skipped: Stubs and Premium |
| setChatMessageAutoDeleteTime (exists) | chats | | `autodelete` | already covered |

Also found while reading: `typing` sent only `typing`, `draft` took only plain text, `send` had no forum-topic target (README:
"Sending into a forum topic ... not wrapped"), `topic` had no pin or history, `contact add` took only a phone number.

## Row 263 (2026-12-17): what Horn gained after row 207

Source: queue rows 208 to 262 (closed by 2026-12-17), the method table (`docs/design/39-method-table.json`: since row 207 only
`messages.getStickerSet`, `messages.getCustomEmojiDocuments` and `messages.getExtendedMedia` moved from Stub to Native, so most of
the new reach is behaviour of methods that were already served), and the TDLib 1.8.68 `td_api.tl` requests that the bot-side
features (rows 107 to 114, 208 to 220) use and that row 207 had skipped. 35 TDLib requests were added to tdcli, in 17 new commands,
about 15 options and subcommands and 25 new update lines. Status as above.

| TDLib request | Area | Method (table) | Command | Status |
|---|---|---|---|---|
| setMessageSenderBlockList (a messageSenderChat) | row 250 | contacts.block (channel peer) | `block|unblock --chat CHAT` | built (and `block USER` fixed: `toggleMessageSenderIsBlocked` is not in 1.8.68) |
| createChatInviteLink (no name, limit or expiry) | row 251 | messages.exportChatInvite | `channel invite CHAT --plain|--name N` | built |
| getStickerSet, searchStickerSet | rows 252, 261 | messages.getStickerSet | `stickerset SET_ID|NAME` | built (needs `[media] sticker_assets`; by name works only for `emojies`, TC-29) |
| getAnimatedEmoji | rows 252, 261 | messages.getStickerSet (AnimatedEmoji) | `animatedemoji EMOJI` | built |
| getCustomEmojiStickers | row 261 | messages.getCustomEmojiDocuments | `customemoji ID...` | built |
| getCustomEmojiReactionAnimations | row 261 | messages.getStickerSet (generic) | `reactionanim` | built |
| getForumTopicDefaultIcons | row 261 | messages.getStickerSet (topic icons) | `topic icons` | built (was skipped as a stub) |
| getThemedEmojiStatuses, getThemedChatEmojiStatuses, getDefaultChatEmojiStatuses | row 261 | account.getDefaultEmojiStatuses, getChannelDefaultEmojiStatuses | `emojistatus themed|chat|themedchat` | built |
| messageDice (initial_state, final_state) | row 261 | messages.getStickerSet (dice) | `diceinfo CHAT MSGID` | built (display of an existing message) |
| sendMessage linkPreviewOptions (url, force_small_media, force_large_media, show_above_text) | rows 210, 230 | messages.sendMedia (inputMediaWebPage), editMessage, saveDraft | `send|reply|edit|draft --previewurl --largepreview --smallpreview --previewabove` | built (needs `link_preview`) |
| getMessage (messageText.link_preview) | rows 192, 210, 230 | messages.getMessages | `linkpreview CHAT MSGID` | built |
| sendMessage inputMessagePaidMedia | row 192 | messages.sendMedia (inputMediaPaidMedia) | `sendpaid CHANNEL STARS PATH...` | built (needs `paid_media_allowed`); buying: not served |
| answerGuestQuery, updateNewGuestQuery | rows 111, 114 | messages.setBotGuestChatResult | `answerguest QUERYID TEXT` | built (operator grant: `operator PUT /operator/v1/guests/BOT`) |
| createBot, getManagedBotToken, getManagedBotAccessSettings, setManagedBotAccessSettings, updateManagedBot | rows 107, 143 | bots.createBot, exportBotToken, editAccessSettings | `managedbot create|token|access` | built (was skipped "not examined"; operator grant `managers/BOT`) |
| setMessageSenderBotVerification, removeMessageSenderBotVerification, userFullInfo.bot_verification | row 106 | bots.setCustomVerification | `botverify set|rm`, `verified USER` | built (operator grant `verifiers/BOT`) |
| sendEphemeralMessage, editEphemeralMessage, deleteEphemeralMessage, deleteMessageEphemeralContent | row 108 | ephemeral.sendMessage, editMessage, deleteMessage | `ephemeral send|edit|del|drop` | built (`drop` only by its error answer); ephemeral id 0, TC-32 |
| loadChatWelcomeMessages, addChatWelcomeMessage, editChatWelcomeMessage, deleteChatWelcomeMessage, deleteAllChatWelcomeMessages | row 108 | ephemeral.getWelcomeMessages and the welcome writes | `welcome CHAT list|add|edit|del|clear` | built |
| shareUsersWithBot, shareChatWithBot | rows 111, 114 | messages.sendBotRequestedPeer | `shareusers`, `sharechat` | built (was skipped "node never sends"; it does now) |
| savePreparedKeyboardButton, getPreparedKeyboardButton | row 111 | bots.requestWebViewButton, getRequestedWebViewButton | `preparedbutton save|get` | built |
| sendMessage replyMarkupShowKeyboard with request buttons | rows 111, 114 | messages.sendMessage | `send --rkb` | built |
| setMenuButton (user_id), getUserFullInfo.bot_info.menu_button | rows 238, 255 | bots.setBotMenuButton, getBotMenuButton | `setmenu TEXT URL --user USER` | built |
| updateMessageReaction, updateMessageReactions, updatePollAnswer, updateNewChatJoinRequest, updateChatMember (bot sessions) | rows 208, 220 | the qts log | `~` lines | built (print only; needs `[bots] mtproto_qts_updates`) |
| updatePoll, updateChatBlockList, updateChatAvailableReactions, updateChatMessageSender, updateChatPermissions, updateChatMessageAutoDeleteTime and 10 more | various | update push | `~` lines, `updates more` | built (print only) |
| getChatMessagePosition (no filter), getRepliedMessage, setPollAnswer on a poll with new fields, editMessageLiveLocation (stop), setChatMessageSender (self) | rows 228, 233, 235, 237, 247 | messages.getSearchResultsPositions, getMessages, editMessage | `position ... empty`, `replied`, `poll --members-only --countries`, `stoplive`, `sendas` | covered by `t89` (no new command) |
| blockMessageSenderFromReplies | row 250 | contacts.blockFromReplies | | skipped: Refused |
| replyToCallbackQueryWithEphemeralMessage and ephemeral media | row 248 | ephemeral.* | | skipped: kept out by the owner |
| getPaymentForm, sendPaymentForm (buy paid media) | row 192 | payments.* | | skipped: payments out of scope |
| createNewStickerSet and every sticker pack call | I-5 | messages.* | | skipped: not served |
| inputMessageReplyToExternalMessage, inputFileRemote, inline media results, animated profile photos, bot hash 0, inputMessageRichMessage, the animation attribute | rows 236 to 244, 249 | | | covered (run 2 of row 263, row 340 for the media blocks) |
| cells, moves, visiting login, QR hop, polls across cells | rows 90 to 198, 219 to 223 | | | no client surface: the same requests work |

## Row 265 sweep 2 (2026-12-18): no new gaps in the command set

The sweep drove all 226 commands (`COMMANDS` of `tdcli.py`; the ten that no script used before, `delphoto editlive expect logout
mute photos probe setbio setname unpin wait whois`, are used by t90 to t99 now) and added no TDLib request. Requests sent through
`call` in `tests/t95_rare_paths.tdcli` and `t97` (scheduled messages, stories, calls, translation, boosts, statistics, gifts,
Stars, payments, business, folders of other users) are listed with the node's answer in `FINDINGS.md` (TC-45); they stay out of
the command set because Horn does not serve them. Counts: 79 scripts, 226 commands, 48 findings (TC-1 to TC-48).

## Row 265 sweep 3 (2026-12-19): one helper command, no new TDLib request needed

`mkfile PATH MEGABYTES` was added (a test helper). The sweep drove all 227 commands and reached 324 of the 378 Native methods; the 54 that
no script calls are listed with their reason in `docs/review/tdcli-coverage.md` of the Horn tree (24 unreachable by TDLib, 16 answered or
refused by TDLib before the server, 2 edge wrappers, the rest in states a run does not produce, one server gap: TC-50 `media_unread`
of voice notes). No TDLib request without a command was found among the reachable ones: the new scripts use `call` for the few that have
no command (`checkChatUsername`, `terminateSession`, `resendRecoveryEmailAddressCode`, `getAutoDownloadSettingsPresets`,
`removeChatActionBar`, `changeImportedContacts`, `processChatJoinRequests`, `deleteChatHistory`, `setChatAccentColor`,
`readAllChatPollVotes`, `deleteAllRecentMessageReactionsFromSender`, `getMenuButton`). Counts: 95 scripts, 227 commands, 55 findings (TC-1 to TC-55).

## Row 265 sweep 4 (2026-12-19): six helper commands, no new TDLib request

`ctl`, `calls`, `cmpfiles`, `barrier`, `share` and `await` were added (test helpers: a node restart in the middle of a script, the node's call
log, a file compare, two processes in step). The sweep drove all 233 commands and reached 330 of the 378 Native methods; the 48 that no script calls
are listed with their reason in `docs/review/tdcli-coverage.md` of the Horn tree (24 unreachable by TDLib, 16 answered or refused by TDLib before
the server, 2 edge wrappers, 6 that no run produced, none of them a server gap now). No TDLib request without a command was found among the reachable
ones: the new scripts use `call` for `getMessageThreadHistory`, `getChatPinnedMessage`, `createForumTopic`, `getUserFullInfo`, `viewMessages`,
`openChat`, `setNetworkType`, `registerDevice`, `sendMessage` with a scheduling state. Counts: 121 scripts, 233 commands, 65 findings (TC-1 to TC-65).

## Row 265 sweep 5 (2026-12-20): six helper commands, no new TDLib request

`repeat`/`endrepeat` (script blocks, two names), `copyfile`, `mkzero`, `seqcheck` and `tdlog` were added (test helpers: unrolled accounts, odd file names, files that compress,
the soak check, the TDLib log). The sweep drove all 239 commands and reached 331 of the 378 Native methods in the node's call log, 333 counting the two that only
the TDLib log shows (`help.getConfig` and `help.getNearestDc`, answered before the dispatcher); `account.confirmPhone` was reached by a waiting deletion (`t165`: the
hash is the `confirmphone` link that Horn posts from 777000 for an account with a young two-step password). The 45 that no script calls are listed with their
reason in `docs/review/tdcli-coverage.md` of the Horn tree. No TDLib request without a command was found among the reachable ones: the new scripts use `call` for
`getChatHistory` and `searchChatMessages` with odd numbers, `sendMessage` with an external reply, `sendPhoneNumberCode` with `phoneNumberCodeTypeConfirmOwnership`,
`checkPhoneNumberCode`, `getCountryCode`, `loadChats`, `answerInlineQuery`, `setMenuButton`, `setCommands`, `pinChatMessage`. Counts: 138 scripts, 239 commands, 80 findings
(TC-1 to TC-80).

## Sweep 6 (2026-12-21)

Sweep 6A (area A) drove all commands of its area with new edge cases and found TC-81 to TC-88; sweep 6B (area B) found TC-131 to TC-143
(`FINDINGS-6b.md`). Native methods in the node call log: 333 of 378 (45 never called, reasons in `docs/review/tdcli-coverage.md`).
Counts: 186 scripts plus 2 two-cell scripts, 244 commands.

## Sweep 10 (2026-12-28): no new gap

No new command and no TDLib request without a command was found. `c229` drives 31 calls that a member of another cell makes on a channel of the home cell (see `README.md`); the 9 forwarded methods that TDLib 1.8.68 does not send
(`deleteParticipantReactions`, `getMessageEditData`, `getExtendedMedia`, `editChatParticipantRank`, `saveDefaultSendAs`, `getSendAs`, `getFutureChatCreatorAfterLeave`, `readDiscussion`, `getUnreadPollVotes`) have no client path and stay covered by the Rust test `w285a` of Horn.
Counts: 229 scripts, 244 commands, 143 findings (TC-1 to TC-143; TC-127 to TC-130 are sweep 10; the counts above that stop at TC-80 are the sweep 5 figures).

Row 291 (2026-12-31): no new command; `c229` and `t163` lines only (see `README.md`). Findings TC-1 to TC-146.
Row 293 (2026-12-31): `sendcontent` and `editcontent` (raw `InputMessageContent`); scripts `t300` to `t309`. Findings TC-1 to TC-147.
Row 263 run 2 (2026-12-31): `rich`, `richtext`, `answermedia`, `--reply SRCCHAT:MSGID` and `--quote`, URLs in the `send*` commands, `--animation`/`--sticker` photos, `user:` buttons; scripts `t310` to `t316`. Findings TC-1 to TC-147 (none new).
Row 294b (2026-12-31): no new command; TDLib check of Horn rows 294 and 295 (see `README.md`). Findings TC-1 to TC-147: TC-144 and TC-147 FIXED.
Row 340 (2026-12-31): `rich` media blocks (`photo:`, `video:`, `audio:`, `document:`, `collage:`, `slideshow:`, `#ID`), `richtext` prints the files; scripts `t317` to `t323`, `c230`; `t302` forward section changed. Findings TC-1 to TC-151 (TC-148 to TC-151 new).
