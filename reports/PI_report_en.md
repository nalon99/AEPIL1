# Architecture of the project

This project uses the OpenAI library as a convenient access to OpenAI Rest API from python. 
The **CustomerSupportAgent** is the core class that handles customer support queries. It also implements a cost estimation of prompt and completion tokens, and in order to monitor costs and performance it logs important metrics to metrics/metrics.csv file.  

The **metrics.csv** log file contains the following columns: 
- timestamp (ISO 8601 format)
- tokens_prompt (number of tokens passed to the input of the AI model)
- tokens_completion (numher of tokens returned by the model)
- total_tokens (is tokens_prompt + tokens_completion)
- latency_ms (is the latency in milliseconds of the AI model to produce its answer from th input prompt)
- estimated_cost_usd (is the estimated cost in USD)

The output is a JSON object containing:
- answer (is the clear and helpful response to user questions)
- confidence (a numerical score ranging from 0 to 1 where 1 means maximum confidence)
- actions (an array of at least one recommended action the user should take)

The class also implements fallback mechanisms for JSON parsing errors and API failures.

## Prompt technique

The prompt technique used is a Zero-shot technique because:  
- Provides instructions and requirements but no full input-output examples
- Defines the role ("helpful customer support AI agent")
- Specifies the output format and structure
- Includes action examples as guidance, not task demonstrations

## Model used

The AI model chosen for this purpose is GPT-4.1 nano because it has a good level of intelligence comparable with GPT-4.0 but with an increased speed. In addition the costs per million tokens are lower than GPT-4.0.  
- GPT-4.0 pricing:
    - Input: $30.00 per 1M tokens (~$0.03 per 1K tokens)
    - Output: $60.00 per 1M tokens (~$0.06 per 1K tokens)
- GPT-4.1-nano pricing:
    - Input: $0.10 per 1M tokens (~$0.0001 per 1K tokens)
    - Output: $0.40 per 1M tokens (~$0.0004 per 1K tokens)


## Metrics summary

Running 4 different user queries to GPT-4.1 nano model, the total estimated cost is about: $0.0002848, which means $284.8 for 4 million of user requests.
Instead, using GPT-4 model the total estimated cost is $0.057 which means $57,000 for 4 million user requests, so 200 times more!


# Results
Here are the list of user's queries submitted to each model, along with the JSON outputs. 

## With GPT-4.1 nano

```json
Customer Support AI Agent - Testing with sample queries:
============================================================

Query: The app crashes on payment after clicking 'Pay'.
Response: {
  "answer": "The app crashing after clicking 'Pay' during payment processing could be caused by a variety of issues, such as app bugs, network problems, or device compatibility issues. First, try restarting your device and ensuring your app is updated to the latest version. If the problem persists, check your internet connection and consider reinstalling the app. If none of these steps work, contact the app's technical support for further assistance.",
  "confidence": 0.8,
  "actions": [
    "Restart your device and update the app to the latest version",
    "Check your internet connection",
    "Reinstall the app if necessary",
    "Contact the app's technical support for further assistance"
  ]
}
----------------------------------------

Query: How do I reset my password?
Response: {
  "answer": "To reset your password, go to the login page and click on the 'Forgot Password?' link. Then, follow the instructions sent to your registered email address to create a new password.",
  "confidence": 1.0,
  "actions": [
    "Visit the login page",
    "Click on 'Forgot Password?'",
    "Check your email for the password reset instructions"
  ]
}
----------------------------------------

Query: I can't find my order confirmation email.
Response: {
  "answer": "If you can't find your order confirmation email, please check your spam or junk folder first. If it's not there, log into your account on the retailer's website to view your recent orders. Alternatively, you can contact customer support with your order details for further assistance.",
  "confidence": 0.9,
  "actions": [
    "Check your spam or junk email folder",
    "Log into your account on the retailer's website to view recent orders",
    "Contact customer support with your order information"
  ]
}
----------------------------------------

Query: The website is loading very slowly.
Response: {
  "answer": "To improve the website's loading speed, try clearing your browser cache, disabling any unnecessary browser extensions, and ensuring your internet connection is stable. Additionally, you can attempt accessing the website from a different device or network to see if the issue persists. If the problem continues, it may be on the website's end, and you should contact their support team for further assistance.",
  "confidence": 0.8,
  "actions": [
    "Clear your browser cache",
    "Disable unnecessary browser extensions",
    "Check your internet connection",
    "Try accessing the website from a different device or network",
    "Contact the website's support team if the issue persists"
  ]
}
```

## With GPT-4

```json
Customer Support AI Agent - Testing with sample queries:
============================================================

Query: The app crashes on payment after clicking 'Pay'.
Response: {
  "answer": "The app crashing during payment could be due to a software bug, outdated app version, or a temporary issue with the payment system.",
  "confidence": 0.9,
  "actions": [
    "Update the application to the latest version to ensure you have the most recent bug fixes.",
    "Clear the app's cache and restart it to remove any temporary data causing the crash.",
    "Check your internet connection to ensure it is stable during the payment process.",
    "If the issue persists, contact technical support and provide details about the crash, including any error messages or the steps leading up to the crash."
  ]
}
----------------------------------------

Query: How do I reset my password?
Response: {
  "answer": "To reset your password, you typically need to go to the login page of the service you're using and click on the 'Forgot Password' or 'Reset Password' link. Follow the instructions provided, which may include entering your email address to receive a password reset link.",
  "confidence": 1.0,
  "actions": [
    "Go to the login page of the service you are trying to access.",
    "Click on the 'Forgot Password' or 'Reset Password' link.",
    "Enter your registered email address and follow the instructions sent to your email.",
    "Check your email inbox (and spam/junk folder) for the password reset email.",
    "Follow the link in the email to create a new password."
  ]
}
----------------------------------------

Query: I can't find my order confirmation email.
Response: {
  "answer": "If you can't find your order confirmation email, it may have been filtered into your spam or junk folder, or there could have been a typo in the email address you provided during checkout.",
  "confidence": 0.95,
  "actions": [
    "Check your spam or junk email folder for the confirmation email.",
    "Search your email inbox for keywords like the store name or 'order confirmation'.",
    "Verify that you used the correct email address during the purchase process.",
    "Contact the store's customer support to confirm your order and request a new confirmation email."
  ]
}
----------------------------------------

Query: The website is loading very slowly.
Response: {
  "answer": "A slow-loading website can be caused by various factors, such as network issues, browser problems, or server-side delays. Let's troubleshoot to identify the cause.",
  "confidence": 0.9,
  "actions": [
    "Check your internet connection to ensure it is stable and has sufficient speed.",
    "Try clearing your browser cache and cookies, as these can sometimes cause slow loading.",
    "Test the website on a different browser or device to see if the issue persists.",
    "Disable any browser extensions or plugins that might be interfering with the website's performance.",
    "If the issue continues, contact the website's support team to report the problem."
  ]
}
```

Those results can be summarized as:

## Query 1: "The app crashes on payment after clicking 'Pay'."

| Aspect | GPT-4.1 nano | GPT-4 |
|--------|--------------|-------|
| **Confidence** | 0.8 | 0.9 |
| **Answer** | The app crashing after clicking 'Pay' during payment processing could be caused by a variety of issues, such as app bugs, network problems, or device compatibility issues. First, try restarting your device and ensuring your app is updated to the latest version. If the problem persists, check your internet connection and consider reinstalling the app. If none of these steps work, contact the app's technical support for further assistance. | The app crashing during payment could be due to a software bug, outdated app version, or a temporary issue with the payment system. |
| **Number of Actions** | 4 | 4 |
| **Actions** | 1. Restart your device and update the app to the latest version<br>2. Check your internet connection<br>3. Reinstall the app if necessary<br>4. Contact the app's technical support for further assistance | 1. Update the application to the latest version to ensure you have the most recent bug fixes.<br>2. Clear the app's cache and restart it to remove any temporary data causing the crash.<br>3. Check your internet connection to ensure it is stable during the payment process.<br>4. If the issue persists, contact technical support and provide details about the crash, including any error messages or the steps leading up to the crash. |

---

## Query 2: "How do I reset my password?"

| Aspect | GPT-4.1 nano | GPT-4 |
|--------|--------------|-------|
| **Confidence** | 1.0 | 1.0 |
| **Answer** | To reset your password, go to the login page and click on the 'Forgot Password?' link. Then, follow the instructions sent to your registered email address to create a new password. | To reset your password, you typically need to go to the login page of the service you're using and click on the 'Forgot Password' or 'Reset Password' link. Follow the instructions provided, which may include entering your email address to receive a password reset link. |
| **Number of Actions** | 3 | 5 |
| **Actions** | 1. Visit the login page<br>2. Click on 'Forgot Password?'<br>3. Check your email for the password reset instructions | 1. Go to the login page of the service you are trying to access.<br>2. Click on the 'Forgot Password' or 'Reset Password' link.<br>3. Enter your registered email address and follow the instructions sent to your email.<br>4. Check your email inbox (and spam/junk folder) for the password reset email.<br>5. Follow the link in the email to create a new password. |

---

## Query 3: "I can't find my order confirmation email."

| Aspect | GPT-4.1 nano | GPT-4 |
|--------|--------------|-------|
| **Confidence** | 0.9 | 0.95 |
| **Answer** | If you can't find your order confirmation email, please check your spam or junk folder first. If it's not there, log into your account on the retailer's website to view your recent orders. Alternatively, you can contact customer support with your order details for further assistance. | If you can't find your order confirmation email, it may have been filtered into your spam or junk folder, or there could have been a typo in the email address you provided during checkout. |
| **Number of Actions** | 3 | 4 |
| **Actions** | 1. Check your spam or junk email folder<br>2. Log into your account on the retailer's website to view recent orders<br>3. Contact customer support with your order information | 1. Check your spam or junk email folder for the confirmation email.<br>2. Search your email inbox for keywords like the store name or 'order confirmation'.<br>3. Verify that you used the correct email address during the purchase process.<br>4. Contact the store's customer support to confirm your order and request a new confirmation email. |

---

## Query 4: "The website is loading very slowly."

| Aspect | GPT-4.1 nano | GPT-4 |
|--------|--------------|-------|
| **Confidence** | 0.8 | 0.9 |
| **Answer** | To improve the website's loading speed, try clearing your browser cache, disabling any unnecessary browser extensions, and ensuring your internet connection is stable. Additionally, you can attempt accessing the website from a different device or network to see if the issue persists. If the problem continues, it may be on the website's end, and you should contact their support team for further assistance. | A slow-loading website can be caused by various factors, such as network issues, browser problems, or server-side delays. Let's troubleshoot to identify the cause. |
| **Number of Actions** | 5 | 5 |
| **Actions** | 1. Clear your browser cache<br>2. Disable unnecessary browser extensions<br>3. Check your internet connection<br>4. Try accessing the website from a different device or network<br>5. Contact the website's support team if the issue persists | 1. Check your internet connection to ensure it is stable and has sufficient speed.<br>2. Try clearing your browser cache and cookies, as these can sometimes cause slow loading.<br>3. Test the website on a different browser or device to see if the issue persists.<br>4. Disable any browser extensions or plugins that might be interfering with the website's performance.<br>5. If the issue continues, contact the website's support team to report the problem. |

---

## Summary Comparison

| Metric | GPT-4.1 nano | GPT-4 | Notes |
|--------|--------------|-------|-------|
| **Average Confidence** | 0.875 | 0.9375 | GPT-4 shows slightly higher confidence across all queries |
| **Answer Style** | More detailed and comprehensive | More concise, then detailed actions | GPT-4.1 nano provides more context in answers; GPT-4 focuses on actionable steps |
| **Action Count (Avg)** | 3.75 actions per query | 4.5 actions per query | GPT-4 typically provides more granular action steps |
| **Verbosity** | Moderate | Less verbose in initial answer, but more detailed actions | GPT-4 structures responses differently with shorter initial answers but more comprehensive actions |
| **Cost Efficiency** | Very cost-effective ($0.10/$0.40 per 1M tokens) | Expensive ($30/$60 per 1M tokens) | GPT-4.1 nano is ~300x cheaper for input, ~150x cheaper for output |

# Improvements

Despite the reduction of cost for high volume requests by using GPT-4.1 nano model, the recommended actions are similar to what suggested by GPT-4 model, but GPT-4 model offers some additional actions, and it has a little better confidence than GPT-4.1 nano model.  
An improvement might be to add more context in the process of building the prompt request, and add more examples to use. 
