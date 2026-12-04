# Testing Phase 2 on your iPhone (preview only)

Preview address: https://ai-law-guide-1.preview.emergentagent.com. Sign in with the test account (test@advocate.app); do not use real customer documents. Use iOS 16.4 or later in Safari or Chrome. The first voice test downloads the speech model (about 75 MB) to the phone, so connect to Wi-Fi first. After that it is cached.

1. **Scanned document:** Case files → create a case → upload a photo of a printed letter (or AirDrop the sample `qa_scan.pdf` from this folder). You should see "Reading on your device…", then the document appears with its text. To prove the image is read on the phone: after one successful scan, switch on Aeroplane mode from the iPhone Control Centre and scan another page. The text is still extracted. Saving it to the case needs the connection again, and only text is sent.
2. **Photographed document:** in the same case, choose Upload → Take Photo, photograph a printed fictional letter, and check that the extracted text appears.
3. **Recording and transcription:** upload a voice memo (Voice Memos → Share → Save to Files), or use `qa_speech_en.mp3`. Expect "Downloading speech recognition to your device… 25% … 100%" the first time, then "Transcribing on your device…". The transcript appears as a case document. Note how long it takes.
4. **Voice input in Lex:** tap the microphone in Lex chat, speak a short question, then stop. The words appear in the message box. Lex does not answer until you press Send.
5. **Privacy hold:** photograph a fictional note saying "I was arrested in 2024". You should see a privacy message, and nothing is sent.
6. **Interruption:** start a first-time voice test and switch Wi-Fi off halfway. You should get a clear "couldn't be read on your device — nothing was sent" message; try again once you're back online.
7. **Case analysis:** with two documents that disagree (for example, the scan and photo samples, which give different tenancy start dates), open the Timeline tab. "Case analysis from your documents" lists the contradiction with page references.

Please report: iPhone model and iOS version, browser, the time for steps 1–3, and anything that failed. Older iPhones (about 3 GB of memory or less) may struggle with voice. If so, the app shows a message and nothing is uploaded.
