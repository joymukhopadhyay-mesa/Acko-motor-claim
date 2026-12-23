# Bilingual pre_call_message (recommended)

The three tool JSONs stay exactly as the brief ships them. Bolna accepts `pre_call_message` as an object
keyed by language code and plays the one matching the caller's current language
(docs: customizations/auto-switch-multilingual-messages). After saving a tool, replace only that line.

## verify_policy
```
"pre_call_message": {"en": "Thank you. One moment while I find your policy.", "hi": "एक पल, आपकी पॉलिसी देखी जा रही है।"},
```

## get_claim_status
```
"pre_call_message": {"en": "Let me check the status of your claim.", "hi": "आपके क्लेम की स्थिति देखी जा रही है।"},
```

## file_claim
```
"pre_call_message": {"en": "Thank you. I am registering your claim now.", "hi": "धन्यवाद, आपका क्लेम अभी दर्ज किया जा रहा है।"},
```
