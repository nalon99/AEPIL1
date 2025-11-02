# AEPIL1 

Example of creating a "Multi-Task Text Utility" AI Agent for customer support.  
The application takes a user question and returns a JSON output.  
The helper tool must return a concise JSON response for any incoming question so downstream systems can display:
- an answer
- a confidence estimate
- recommended actions

The JSON output is structures as this:  
```json
{
    "answer" : <the answer>,
    "confidence" : <the level of confidence of the answwer>,
    "actions" : [<action1>, <action2>, ..., <last action>]
}

```
In order to monitor usage, per-query metrics (number of tokens, latency, estimated cost in USD) are required to be logged into a csv file (metrics.csv) inside metrics folder. Each row of the csv file contains different columns with tokens (prompt / completion / total), latency_ms, and estimated_cost_usd.

## Setup

To run this project at least python 3.9.x is required, then to install required packages follow:    
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

An OpenAI key must be set in the .env file located in the project folder, for example:
```bash
OPENAI_API_KEY=<OpenAI Key>
OPENAI_MODEL=gpt-4.1-nano
USE_OPEN_ROUTER=true
```
The variable USE_OPEN_ROUTER is optional and if set to true, the OPENAI_API_KEY must be the OPEN ROUTER API Key.  
It is possible to use GPT-4 model instead of GPT-4.1 nano by setting **OPENAI_MODEL=gpt-4**.  

## How to run
 
From the project folder run:  
```bash
python src/run_query.py
```

Example of user's queries are contained in the main section of run_query.py script.  


## Optional feature
### Safety handling 

The script src/safety.py implements security measures to prevent adversarial prompting and jailbreak attempts by sanitizing the user input if possibile, or block it.  

To run this added feature:
```bash
python src/safety.py
```

## How to test

Tests are written using pytest.  
```py
# Run all tests
pytest tests/test_core.py -v

# Run with coverage
pytest tests/test_core.py --cov=src --cov-report=html

# Run specific test class
pytest tests/test_core.py::TestCustomerSupportAgent -v

# Run specific test method
pytest tests/test_core.py::TestCustomerSupportAgent::test_response_validation_valid -v

# Run parametrized tests only
pytest tests/test_core.py -k "parametrize" -v

# Run with custom markers
pytest tests/test_core.py -m "not slow" -v
```

## How to reproduce metrics

Metrics are automatically logged to `metrics/metrics.csv` each time you run a query through the agent. To reproduce the metrics:

1. **Run the agent** with sample queries:
   ```bash
   python src/run_query.py
   ```

2. **Check the metrics file**: After execution, metrics are saved in `metrics/metrics.csv` with the following columns:
   - `timestamp`: ISO 8601 timestamp of the query
   - `tokens_prompt`: Number of input tokens sent to the model
   - `tokens_completion`: Number of output tokens generated
   - `total_tokens`: Sum of prompt and completion tokens
   - `latency_ms`: Response time in milliseconds
   - `estimated_cost_usd`: Estimated cost based on model pricing

3. **View metrics**: You can view the CSV file directly or analyze it with tools like pandas:
   ```python
   import pandas as pd
   df = pd.read_csv('metrics/metrics.csv')
   print(df.describe())
   ```

**Note**: The cost calculation depends on the model specified in `OPENAI_MODEL`:
- `gpt-4`: $0.03 per 1K input tokens, $0.06 per 1K output tokens
- `gpt-4.1-nano`: $0.0001 per 1K input tokens, $0.0004 per 1K output tokens

Each query in the `main()` function of `run_query.py` will generate one row in the metrics file.

## Known limitations

- **Model support**: Only supports `gpt-4` and `gpt-4.1-nano` models. Unknown models default to GPT-4.1 nano pricing.
- **No conversation context**: Each query is processed independently without conversation history or memory of previous interactions.
- **Fixed response length**: Maximum output tokens are capped at 500, which may truncate longer responses.
- **Zero-shot approach**: The agent uses a zero-shot prompt technique without examples or few-shot learning, which may limit performance on complex or domain-specific queries.
- **JSON parsing recovery**: If the model returns invalid JSON, an additional API call is made to fix it, which increases latency and cost.
- **Cost estimation**: Pricing is hardcoded and may not reflect real-time OpenAI pricing changes. Actual costs may vary.
- **Metrics storage**: Metrics are logged to a simple CSV file without built-in aggregation, analytics, or retention policies.




