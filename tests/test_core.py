# At least one test (e.g., token counting or JSON schema validation) with run instructions.
import pytest
import json
import os
import tempfile
import shutil
from unittest.mock import Mock, patch
import sys
from pathlib import Path

# Add src directory to path to import the agent
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from run_query import CustomerSupportAgent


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
        """Test cost estimation calculation"""
        cost = agent._estimate_cost(1000, 500)  # 1K prompt + 500 completion tokens
        expected_cost = (1000/1000) * 0.03 + (500/1000) * 0.06  # 0.03 + 0.03 = 0.06
        assert abs(cost - expected_cost) < 0.0001
    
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
    
    @pytest.mark.parametrize("prompt_tokens,completion_tokens,expected_cost", [
        (150, 75, (150/1000) * 0.03 + (75/1000) * 0.06),
        (1000, 500, (1000/1000) * 0.03 + (500/1000) * 0.06),
        (0, 0, 0.0),
        (2000, 1000, (2000/1000) * 0.03 + (1000/1000) * 0.06)
    ])
    def test_token_counting_accuracy(self, agent, prompt_tokens, completion_tokens, expected_cost):
        """Test token counting accuracy with various inputs"""
        cost = agent._estimate_cost(prompt_tokens, completion_tokens)
        assert abs(cost - expected_cost) < 0.000001
    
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
                assert data_row[5].replace('.', '').isdigit()  # cost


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