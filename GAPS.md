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
