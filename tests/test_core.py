# At least one test (e.g., token counting or JSON schema validation) with run instructions.
import pytest
import json
import os
import tempfile
import shutil
import warnings
from unittest.mock import Mock, patch
import sys
from pathlib import Path

# Add src directory to path to import the agent
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from run_query import CustomerSupportAgent, MODEL_PRICING


def get_current_model():
    """Get the current model from environment variable or default"""
    return os.getenv("OPENAI_MODEL", "gpt-4.1-nano")


def get_model_pricing(model=None):
    """Get pricing for a specific model or current model"""
    model = model or get_current_model()
    return MODEL_PRICING.get(model, MODEL_PRICING["gpt-4"])


@pytest.fixture
def temp_dir():
    """Create temporary directory for test metrics"""
    test_dir = tempfile.mkdtemp()
    original_cwd = os.getcwd()
    os.chdir(test_dir)
    yield test_dir
    os.chdir(original_cwd)
    shutil.rmtree(test_dir)


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client with sample response"""
    mock_client = Mock()
    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message.content = json.dumps({
        "answer": "Test answer",
        "confidence": 0.8,
        "actions": ["Test action 1", "Test action 2"]
    })
    mock_response.usage = Mock()
    mock_response.usage.prompt_tokens = 100
    mock_response.usage.completion_tokens = 50
    
    mock_client.chat.completions.create.return_value = mock_response
    return mock_client


@pytest.fixture
def agent(mock_openai_client, temp_dir):
    """Create CustomerSupportAgent instance for testing"""
    with patch('run_query.OpenAI', return_value=mock_openai_client):
        return CustomerSupportAgent()


class TestCustomerSupportAgent:
    """Test suite for CustomerSupportAgent using pytest"""
    
    def test_agent_initialization(self, agent):
        """Test that the agent initializes correctly"""
        assert agent.client is not None
        assert agent.metrics_file == "metrics/metrics.csv"
        assert os.path.exists("metrics/metrics.csv")
    
    def test_model_configuration(self, agent):
        """Test that the agent uses the correct model from environment"""
        expected_model = get_current_model()
        assert agent.model == expected_model
    
    def test_model_defaults_to_nano_when_missing(self, temp_dir):
        """Test that missing OPENAI_MODEL defaults to gpt-4.1-nano"""
        # Temporarily remove OPENAI_MODEL if it exists
        original_model = os.environ.pop("OPENAI_MODEL", None)
        try:
            # Reload dotenv to ensure it doesn't interfere
            with patch('run_query.load_dotenv'):
                with patch('run_query.OpenAI'):
                    agent = CustomerSupportAgent()
                    assert agent.model == "gpt-4.1-nano"
        finally:
            # Restore original value if it existed
            if original_model is not None:
                os.environ["OPENAI_MODEL"] = original_model
    
    def test_invalid_model_warns_and_defaults(self, temp_dir):
        """Test that invalid OPENAI_MODEL values warn and default to gpt-4.1-nano"""
        original_model = os.environ.pop("OPENAI_MODEL", None)
        try:
            # Set an invalid model
            os.environ["OPENAI_MODEL"] = "invalid-model-name"
            
            # Reload dotenv to ensure it doesn't interfere
            with patch('run_query.load_dotenv'):
                with patch('run_query.OpenAI'):
                    with warnings.catch_warnings(record=True) as w:
                        warnings.simplefilter("always")
                        agent = CustomerSupportAgent()
                        
                        # Should have issued a warning
                        assert len(w) == 1
                        assert issubclass(w[0].category, UserWarning)
                        assert "not a supported model" in str(w[0].message)
                        assert "gpt-4.1-nano" in str(w[0].message)
                        
                        # Should default to gpt-4.1-nano
                        assert agent.model == "gpt-4.1-nano"
        finally:
            # Restore original value if it existed
            if original_model is not None:
                os.environ["OPENAI_MODEL"] = original_model
            else:
                os.environ.pop("OPENAI_MODEL", None)
    
    @pytest.mark.parametrize("valid_model", ["gpt-4", "gpt-4.1-nano"])
    def test_valid_models_accepted(self, temp_dir, valid_model):
        """Test that valid models are accepted without warnings"""
        original_model = os.environ.pop("OPENAI_MODEL", None)
        try:
            os.environ["OPENAI_MODEL"] = valid_model
            
            # Reload dotenv to ensure it doesn't interfere
            with patch('run_query.load_dotenv'):
                with patch('run_query.OpenAI'):
                    with warnings.catch_warnings(record=True) as w:
                        warnings.simplefilter("always")
                        agent = CustomerSupportAgent()
                        
                        # Should not issue warnings
                        assert len(w) == 0
                        
                        # Should use the specified model
                        assert agent.model == valid_model
        finally:
            # Restore original value if it existed
            if original_model is not None:
                os.environ["OPENAI_MODEL"] = original_model
            else:
                os.environ.pop("OPENAI_MODEL", None)
    
    def test_metrics_file_creation(self, agent):
        """Test that metrics file is created with correct headers"""
        assert os.path.exists("metrics/metrics.csv")
        
        with open("metrics/metrics.csv", 'r') as file:
            import csv
            reader = csv.reader(file)
            headers = next(reader)
            expected_headers = ['timestamp', 'tokens_prompt', 'tokens_completion', 'total_tokens', 'latency_ms', 'estimated_cost_usd']
            assert headers == expected_headers
    
    def test_cost_estimation(self, agent):
        """Test cost estimation calculation based on current model"""
        current_model = get_current_model()
        pricing = get_model_pricing(current_model)
        
        prompt_tokens = 1000
        completion_tokens = 500
        cost = agent._estimate_cost(prompt_tokens, completion_tokens)
        
        expected_cost = (prompt_tokens / 1000) * pricing["input"] + (completion_tokens / 1000) * pricing["output"]
        assert abs(cost - expected_cost) < 0.0001, f"Cost mismatch for model {current_model}"
    
    def test_cost_estimation_with_explicit_model(self, agent):
        """Test cost estimation with explicit model parameter"""
        # Test GPT-4 pricing
        cost_gpt4 = agent._estimate_cost(1000, 500, model="gpt-4")
        expected_gpt4 = (1000/1000) * 0.03 + (500/1000) * 0.06
        assert abs(cost_gpt4 - expected_gpt4) < 0.0001
        
        # Test GPT-4.1-nano pricing
        cost_nano = agent._estimate_cost(1000, 500, model="gpt-4.1-nano")
        expected_nano = (1000/1000) * 0.0001 + (500/1000) * 0.0004
        assert abs(cost_nano - expected_nano) < 0.0001
    
    def test_system_prompt_structure(self, agent):
        """Test that system prompt contains required elements"""
        prompt = agent._get_system_prompt()
        
        # Check that prompt contains key instructions
        assert "answer" in prompt.lower()
        assert "confidence" in prompt.lower()
        assert "actions" in prompt.lower()
        assert "json" in prompt.lower()
    
    def test_response_validation_valid(self, agent):
        """Test response validation with valid data"""
        valid_data = {
            "answer": "This is a test answer",
            "confidence": 0.8,
            "actions": ["Action 1", "Action 2"]
        }
        assert agent._validate_response(valid_data) is True
    
    @pytest.mark.parametrize("invalid_data", [
        # Missing answer
        {"confidence": 0.8, "actions": ["Action 1"]},
        # Missing confidence
        {"answer": "Test answer", "actions": ["Action 1"]},
        # Missing actions
        {"answer": "Test answer", "confidence": 0.8},
        # Invalid confidence type
        {"answer": "Test answer", "confidence": "high", "actions": ["Action 1"]},
        # Invalid confidence range
        {"answer": "Test answer", "confidence": -0.1, "actions": ["Action 1"]},
        # Invalid actions type
        {"answer": "Test answer", "confidence": 0.8, "actions": "single action"},
        # Empty actions
        {"answer": "Test answer", "confidence": 0.8, "actions": []}
    ])
    def test_response_validation_invalid(self, agent, invalid_data):
        """Test response validation with various invalid data"""
        assert agent._validate_response(invalid_data) is False
    
    def test_fallback_response_creation(self, agent):
        """Test fallback response creation"""
        user_question = "Test question"
        fallback = agent._create_fallback_response(user_question)
        
        # Check structure
        assert "answer" in fallback
        assert "confidence" in fallback
        assert "actions" in fallback
        
        # Check values
        assert isinstance(fallback["confidence"], (int, float))
        assert 0.0 <= fallback["confidence"] <= 1.0
        assert isinstance(fallback["actions"], list)
        assert len(fallback["actions"]) > 0
        assert user_question in fallback["answer"]
    
    def test_process_query_success(self, agent):
        """Test successful query processing"""
        result = agent.process_query("Test question")
        
        # Check response structure
        assert "answer" in result
        assert "confidence" in result
        assert "actions" in result
        
        # Check that metrics were logged
        assert os.path.exists("metrics/metrics.csv")
        
        # Verify metrics file has data (header + 1 row)
        with open("metrics/metrics.csv", 'r') as file:
            lines = file.readlines()
            assert len(lines) > 1  # More than just header
    
    def test_process_query_json_error_recovery(self, mock_openai_client, temp_dir):
        """Test JSON error recovery mechanism"""
        # Mock first call to return invalid JSON
        mock_response_invalid = Mock()
        mock_response_invalid.choices = [Mock()]
        mock_response_invalid.choices[0].message.content = "Invalid JSON content"
        mock_response_invalid.usage = Mock()
        mock_response_invalid.usage.prompt_tokens = 100
        mock_response_invalid.usage.completion_tokens = 50
        
        # Mock second call to return valid JSON
        mock_response_fix = Mock()
        mock_response_fix.choices = [Mock()]
        mock_response_fix.choices[0].message.content = json.dumps({
            "answer": "Fixed answer",
            "confidence": 0.7,
            "actions": ["Fixed action"]
        })
        mock_response_fix.usage = Mock()
        mock_response_fix.usage.prompt_tokens = 100
        mock_response_fix.usage.completion_tokens = 50
        
        mock_openai_client.chat.completions.create.side_effect = [
            mock_response_invalid,
            mock_response_fix
        ]
        
        with patch('run_query.OpenAI', return_value=mock_openai_client):
            agent = CustomerSupportAgent()
            result = agent.process_query("Test question")
        
        # Should still return valid structure
        assert "answer" in result
        assert "confidence" in result
        assert "actions" in result
    
    def test_process_query_api_error_fallback(self, temp_dir):
        """Test fallback when API call fails"""
        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        
        with patch('run_query.OpenAI', return_value=mock_client):
            agent = CustomerSupportAgent()
            result = agent.process_query("Test question")
        
        # Should return fallback response
        assert "answer" in result
        assert "confidence" in result
        assert "actions" in result
        assert "trouble processing" in result["answer"]
    
    @pytest.mark.parametrize("model_name,prompt_tokens,completion_tokens", [
        ("gpt-4", 150, 75),
        ("gpt-4", 1000, 500),
        ("gpt-4", 0, 0),
        ("gpt-4", 2000, 1000),
        ("gpt-4.1-nano", 150, 75),
        ("gpt-4.1-nano", 1000, 500),
        ("gpt-4.1-nano", 0, 0),
        ("gpt-4.1-nano", 2000, 1000),
    ])
    def test_token_counting_accuracy(self, agent, model_name, prompt_tokens, completion_tokens):
        """Test token counting accuracy with various inputs and models"""
        pricing = MODEL_PRICING[model_name]
        expected_cost = (prompt_tokens / 1000) * pricing["input"] + (completion_tokens / 1000) * pricing["output"]
        cost = agent._estimate_cost(prompt_tokens, completion_tokens, model=model_name)
        assert abs(cost - expected_cost) < 0.000001, f"Cost mismatch for {model_name}"
    
    def test_metrics_logging_format(self, agent):
        """Test that metrics are logged in correct CSV format"""
        agent.process_query("Test question")
        
        # Read metrics file
        with open("metrics/metrics.csv", 'r') as file:
            lines = file.readlines()
            
            # Check header
            header = lines[0].strip().split(',')
            expected_header = ['timestamp', 'tokens_prompt', 'tokens_completion', 'total_tokens', 'latency_ms', 'estimated_cost_usd']
            assert header == expected_header
            
            # Check data row
            if len(lines) > 1:
                data_row = lines[1].strip().split(',')
                assert len(data_row) == 6  # All 6 columns present
                
                # Check that numeric values are present
                assert data_row[1].isdigit()  # prompt tokens
                assert data_row[2].isdigit()  # completion tokens
                assert data_row[3].isdigit()  # total tokens
                assert data_row[4].replace('.', '').isdigit()  # latency
                # Cost may have decimal point, check it's a valid number
                # Handle both regular decimal format and scientific notation
                try:
                    float(data_row[5])  # Try to parse as float to validate
                    assert True  # If it parses, it's a valid number
                except ValueError:
                    assert False, f"Cost value '{data_row[5]}' is not a valid number"
    
    def test_cost_calculation_matches_model(self, agent):
        """Test that cost calculation uses the model configured in the agent"""
        current_model = agent.model
        pricing = get_model_pricing(current_model)
        
        # Test with sample tokens
        prompt_tokens = 1000
        completion_tokens = 500
        cost = agent._estimate_cost(prompt_tokens, completion_tokens)
        
        # Calculate expected cost based on agent's model
        expected_cost = (prompt_tokens / 1000) * pricing["input"] + (completion_tokens / 1000) * pricing["output"]
        
        assert abs(cost - expected_cost) < 0.000001, \
            f"Cost calculation mismatch for model {current_model}. Expected {expected_cost}, got {cost}"


class TestJSONSchemaValidation:
    """Test JSON schema validation for responses using pytest"""
    
    @pytest.fixture
    def agent(self):
        with patch('run_query.OpenAI'):
            return CustomerSupportAgent()
    
    @pytest.mark.parametrize("valid_response", [
        {
            "answer": "Clear answer",
            "confidence": 0.9,
            "actions": ["Action 1"]
        },
        {
            "answer": "Another answer",
            "confidence": 0.5,
            "actions": ["Action A", "Action B", "Action C"]
        },
        {
            "answer": "Answer with confidence 1.0",
            "confidence": 1.0,
            "actions": ["Single action"]
        }
    ])
    def test_valid_json_schema(self, agent, valid_response):
        """Test that valid JSON responses match expected schema"""
        assert agent._validate_response(valid_response) is True
    
    @pytest.mark.parametrize("invalid_response", [
        # Missing answer
        {"confidence": 0.8, "actions": ["Action 1"]},
        # Missing confidence
        {"answer": "Test answer", "actions": ["Action 1"]},
        # Missing actions
        {"answer": "Test answer", "confidence": 0.8},
        # Invalid confidence type
        {"answer": "Test answer", "confidence": "high", "actions": ["Action 1"]},
        # Invalid confidence range
        {"answer": "Test answer", "confidence": -0.1, "actions": ["Action 1"]},
        # Invalid actions type
        {"answer": "Test answer", "confidence": 0.8, "actions": "single action"},
        # Empty actions
        {"answer": "Test answer", "confidence": 0.8, "actions": []}
    ])
    def test_invalid_json_schema(self, agent, invalid_response):
        """Test that invalid JSON responses are rejected"""
        assert agent._validate_response(invalid_response) is False


# Additional pytest-specific tests
class TestPytestFeatures:
    """Demonstrate pytest-specific features"""
    
    @pytest.fixture
    def agent(self):
        with patch('run_query.OpenAI'):
            return CustomerSupportAgent()
    
    @pytest.mark.skip(reason="Example of skipped test")
    def test_skipped_example(self, agent):
        """This test is skipped as an example"""
        assert False  # This won't run
    
    @pytest.mark.xfail(reason="Example of expected failure")
    def test_expected_failure_example(self, agent):
        """This test is expected to fail"""
        assert False  # This is expected to fail
    
    def test_with_custom_mark(self, agent):
        """Test with custom pytest mark"""
        # This could be run with: pytest -m "not slow"
        assert agent is not None
    
    @pytest.mark.parametrize("confidence", [0.0, 0.5, 1.0])
    def test_confidence_boundaries(self, agent, confidence):
        """Test confidence validation at boundaries"""
        valid_data = {
            "answer": "Test answer",
            "confidence": confidence,
            "actions": ["Action 1"]
        }
        assert agent._validate_response(valid_data) is True


# Model-specific cost tests
class TestModelSpecificCosts:
    """Test cost calculations for different models"""
    
    @pytest.fixture
    def agent(self):
        with patch('run_query.OpenAI'):
            return CustomerSupportAgent()
    
    def test_gpt4_pricing(self, agent):
        """Test GPT-4 pricing calculations"""
        pricing = MODEL_PRICING["gpt-4"]
        
        # Test various token combinations
        test_cases = [
            (1000, 500, (1000/1000) * pricing["input"] + (500/1000) * pricing["output"]),
            (150, 75, (150/1000) * pricing["input"] + (75/1000) * pricing["output"]),
            (0, 0, 0.0),
        ]
        
        for prompt_tokens, completion_tokens, expected_cost in test_cases:
            cost = agent._estimate_cost(prompt_tokens, completion_tokens, model="gpt-4")
            assert abs(cost - expected_cost) < 0.000001, \
                f"GPT-4 cost mismatch for {prompt_tokens}/{completion_tokens} tokens"
    
    def test_gpt41_nano_pricing(self, agent):
        """Test GPT-4.1-nano pricing calculations"""
        pricing = MODEL_PRICING["gpt-4.1-nano"]
        
        # Test various token combinations
        test_cases = [
            (1000, 500, (1000/1000) * pricing["input"] + (500/1000) * pricing["output"]),
            (150, 75, (150/1000) * pricing["input"] + (75/1000) * pricing["output"]),
            (0, 0, 0.0),
        ]
        
        for prompt_tokens, completion_tokens, expected_cost in test_cases:
            cost = agent._estimate_cost(prompt_tokens, completion_tokens, model="gpt-4.1-nano")
            assert abs(cost - expected_cost) < 0.000001, \
                f"GPT-4.1-nano cost mismatch for {prompt_tokens}/{completion_tokens} tokens"
    
    def test_default_model_fallback(self, agent):
        """Test that unknown models default to GPT-4 pricing"""
        unknown_model_cost = agent._estimate_cost(1000, 500, model="unknown-model")
        gpt4_cost = agent._estimate_cost(1000, 500, model="gpt-4")
        assert abs(unknown_model_cost - gpt4_cost) < 0.000001
