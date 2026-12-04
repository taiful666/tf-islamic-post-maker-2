# প্রশান্তির বার্তা · রিল মেকার

কুরআনের আয়াত দিয়ে রিল ভিডিও বানানোর অ্যাপ (TF CineMotion)।

- **ওয়েব ভার্সন:** https://taiful666.github.io/tf-islamic-post-maker-2/
- **অ্যান্ড্রয়েড অ্যাপ (সবসময় সর্বশেষ ভার্সন):** https://github.com/taiful666/tf-islamic-post-maker-2/releases/latest/download/prosantir-barta.apk

পিসিতে `index.html` ডাবল-ক্লিক করেও চালানো যায়, সার্ভার বা ইনস্টল লাগে না।

## কীভাবে তৈরি হয়
`main` ব্রাঞ্চে কিছু পুশ করলেই GitHub Actions (`.github/workflows/build.yml`):
1. ওয়েব অ্যাপটা `gh-pages` ব্রাঞ্চে তুলে দেয় (ওয়েব ভার্সন)।
2. `android/` ফোল্ডারের অ্যাপের ভেতরে ওয়েব অ্যাপটা ভরে APK বানায়, সিগনেচার কি দিয়ে সাইন করে, আর `v1.0.<বিল্ড নম্বর>` নামে Release-এ রাখে।

অ্যাপ খোলার সময় নতুন Release আছে কিনা দেখে, থাকলে নামাতে বলে। একই কি দিয়ে সাইন করা, তাই নতুনটা পুরোনোটার ওপর আপডেট হয়ে বসে।

## সিগনেচার কি
- কি-টা তালা দেওয়া অবস্থায় আছে: `android/signing/release.p12.enc`।
- তালার পাসওয়ার্ড থাকে রিপোর Settings → Secrets and variables → Actions → `TF_KEY_PASS`-এ।
- পাসওয়ার্ড হারালে আর আপডেট দেওয়া যাবে না (নতুন কি মানে ফোন থেকে অ্যাপ মুছে আবার বসাতে হবে)। তাই পাসওয়ার্ডটা নিরাপদে রাখুন।

## অ্যান্ড্রয়েড অ্যাপ সম্পর্কে
- ওয়েব অ্যাপ `https://appassets.androidplatform.net/assets/www/index.html` ঠিকানায় চলে (WebViewAssetLoader), পুরোপুরি অফলাইনে।
- `TFAndroid` নামের সংযোগ: `saveBegin/saveChunk/saveEnd` (ভিডিও টুকরো টুকরো করে গ্যালারিতে সেভ, Movies/ProsantirBarta), `shareLast()` (শেয়ার), `keepAwake()` (ভিডিও বানানোর সময় স্ক্রিন চালু থাকে আর অ্যাপ থামে না), `appVersion()`।
- Cartesia ভয়েস আর আপডেট দেখার জন্য ইন্টারনেট লাগে।
