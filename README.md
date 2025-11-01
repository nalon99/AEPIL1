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

To run this project python 3.13 is required, then to install required packates follow:    
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

An OpenAI key must be set in the .env file located in the project folder such as:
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


## Known limitations





