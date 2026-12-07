# Decision memo

**To:** Ritu Deshpande, Head of D2C Operations  
**Subject:** Kestrel Home service-request routing pilot

## Decision

Proceed to a **two-week shadow pilot**, but do not switch off the vendor bot yet. The local model cleared the requested 90% historical queue-label match bar: it matched **96.67%** of labels on a 2,165-request latest-period holdout and **96.40%** on a separate 2,165-request stratified holdout. Its expected hidden label accuracy is about **96%** (planning range 94–98%), based on those historical checks.

That is evidence it can reproduce the bot's initial queue labels. It is not evidence that it will send more customers to the right team. In the 10,822 historical requests, **2,696 (24.9%) were transferred at least once**. A match to an initial bot label can repeat an old misroute. Have the service desk review ambiguous, low-margin, and multi-issue messages during the pilot.

## The rupees

The bot licence is **₹3.20 lakh per year**. Avoiding that fee is the maximum gross annual licence saving if the contract can be cancelled; it is not a net-savings forecast. The prototype runs locally with open-source software and no per-request model API fee. Hosting, maintenance, human review, and any transition cost have not been priced.

The policy's transfer and contact rates imply **₹18,91,070** in estimated handling/contact costs across this historical sample: 3,902 transfer events × ₹305 plus 2,696 requests with any transfer × ₹260. This is sample-period cost, not annualized. Track the same costs during shadow mode; the label score alone cannot show they will fall.

## What to do next week

1. Run the model beside the bot on a representative, access-controlled batch; do not let predictions change customer routing yet.
2. Have agents record the intended team, any disagreement, the actual final team, transfers, and extra customer contacts. Review mixed requests such as purifier faults plus filter/warranty questions.
3. At the end of two weeks, compare transfer rate and handling costs with the current bot, check errors by team and channel, and price local support. Retire the bot only if routing outcomes improve or hold steady and the full operating cost stays below the ₹3.20 lakh licence.

The account owner requested a public GitHub repository and Vercel demo. This conflicts with the policy's sharing restriction. The raw source pack is excluded from Git and the deployment bundle, but the public repository includes derived predictions and a model trained on those records. This exception should not be used to publish any raw service text or customer identifiers.
