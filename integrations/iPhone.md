# Private iPhone and laptop access

1. On Windows install Tailscale with the -RemoteTools installer option, then sign in yourself. Join only your approved iPhone and laptop. In the Tailscale admin console enable MagicDNS, review device approval and narrow grants to these source devices and this desktop on TCP 443 and 8443, optionally 10000. Remove overlapping broad access only after checking the impact on your other devices. A default allow-all policy is insufficient. Approve HTTPS certificates only if comfortable with the machine DNS name appearing in public certificate transparency logs.
2. Run .\integrations\PrivateAccess.ps1 -ApprovedDevicesOnly in the project after reviewing the policy. Add -IncludeNotifications for ntfy. It refuses an existing Serve map. Never enable Funnel, router forwarding or remote access to the n8n editor.
3. Copy the exact generated URLs from private/addresses.txt. Port 443 is WebUI, 8443 is the adapter and 10000 is optional ntfy. The DNS name needs your login and cannot be determined in advance. Open the first URL from Safari on cellular with Tailscale active, sign in and send a synthetic question. Repeat from the laptop. Confirm access fails with Tailscale disconnected.
4. For ntfy, add the private 10000 server in the iOS app, sign in with owner and ALERTPW, subscribe to ai-health and run notify. Test with the app open. Instant background iOS delivery usually needs ntfy.sh polling signals and Apple push services. Upstream forwarding is off. Expect delays or foreground-only refresh. See https://docs.ntfy.sh/config/#ios-instant-notifications.

## Build one Shortcut, then duplicate

Use Shortcuts → + → New Shortcut. Name it Ask Local AI. Add Ask for Input, type Text, prompt Question. Add URL containing the exact 8443 address followed by /v1/ask. Add Get Contents of URL. Expand options, select POST, add header Authorization with the word Bearer, one space, and the PHONE value kept on your device. Set Request Body to JSON. Add a Text field named text with the Ask for Input magic variable. Add Get Dictionary Value for answer from Contents of URL. Add Show Result. Test with “What is 3 plus 4?”. If an error is returned inspect error instead. Protect the shortcut like a password. Review iCloud sync, avoid shared devices and never publish the shortcut. A signed import requires Apple tooling unavailable here.

Duplicate it for each row. Replace the last URL component and first action as shown. For share inputs open Details → Show in Share Sheet, choose the input type and set the text value to the indicated output. Keep the same authorization and response steps.

| Shortcut | Route | Input and result |
|---|---|---|
| Ask Local AI | ask | Ask for Input → text → Show Result |
| Speak Local AI | ask | Dictate Text → text, then Speak Text after Get Dictionary Value. Invoke by shortcut name with Siri. |
| Summarize Selection | summary | Share Text → Get Text from Input → text |
| Summarize Webpage | summary | Share Safari Web Pages → Get Article from Web Page → Get Details of Articles (Body) → Get Text. Shorten to 8,000 characters or share a selection. Never send the URL alone. |
| Analyze Screenshot | image | Share Images → Resize Image to 1024 pixels wide → Convert Image to JPEG → Base64 Encode with line breaks None. Put encoded value in a second Text field image and set text to Describe this screenshot. |
| Draft iMessage | reply | Copy the message manually → Get Clipboard → Show Alert with Cancel → text. Show Result then optionally Copy to Clipboard. Paste and send yourself. |
| Extract Tasks | tasks | Share Text → Get Text → text. Show the resulting JSON without creating reminders. |
| Extract Events | events | Share Text → Get Text → text. Review dates, timezone and location manually. |
| Remember | store | Ask for Input → Show Alert with Cancel and the note → original input as text. Save only once. |
| Recall | recall | Ask for Input → text. Verify important answers against the stored note. |
| Run Workflow | health | Remove input prompt. Send an empty JSON dictionary or text set to check. Duplicate with notify for a fixed test alert. |

For a message trigger choose Automation → Message → specific sender or phrase → Run After Confirmation where offered. Pass the trigger's available message content to a review step, then Run Shortcut with that input in place of Get Clipboard. If iOS does not expose the body, use the copy shortcut. There is no general inbox access here. Do not add Send Message, Add Event or automatic reply actions. The desktop health schedule runs unattended. Phone shortcuts are user-triggered. Dictation, Siri and webpage processing may use Apple or publisher services depending on device settings.

Replace the three example device names in ShowAccessPolicy.ps1 before previewing grants. Review the output without overwriting unrelated policies.
