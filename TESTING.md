---
name: testing-framework
description: "Comprehensive testing framework for Project JARVIS. Use for writing tests, running test suites, analyzing coverage, and ensuring code quality. Supports Python pytest and JavaScript Jest."
argument-hint: "Module or feature to test"
---

# Testing Framework

## When to Use
- Writing unit tests for new functions
- Creating integration tests for multi-component flows
- Debugging test failures
- Improving test coverage
- Validating edge cases

## Test Types

### Unit Tests
Test individual functions in isolation:

```python
# tests/unit/test_sandbox.py
import pytest
from brain.sandbox import enforce_sandbox_execution

def test_sandbox_allows_valid_paths():
    """Valid paths within workspace should be allowed."""
    result = enforce_sandbox_execution("C:\\Jarvis_Workspace\\file.txt", "write")
    assert result is True

def test_sandbox_blocks_invalid_paths():
    """Paths outside workspace should raise PermissionError."""
    with pytest.raises(PermissionError):
        enforce_sandbox_execution("C:\\System32\\malware.exe", "write")

def test_sandbox_handles_relative_paths():
    """Relative paths should be resolved correctly."""
    result = enforce_sandbox_execution("./file.txt", "read")
    assert result is True
```

```javascript
// tests/unit/gestureDetector.test.js
describe('GestureDetector', () => {
  it('should detect PINCH gesture', () => {
    const detector = new GestureDetector();
    const landmarks = createMockPinchGesture();
    const result = detector.detect(landmarks);
    expect(result.gesture).toBe('PINCH');
  });

  it('should handle empty landmarks', () => {
    const detector = new GestureDetector();
    const result = detector.detect([]);
    expect(result).toBeNull();
  });
});
```

### Integration Tests
Test multiple components working together:

```python
# tests/integration/test_agent_workflow.py
@pytest.fixture
def agent():
    """Create test agent with mocked dependencies."""
    return CoderAgent(workspace="C:\\Test_Workspace")

def test_agent_full_workflow(agent):
    """Test agent can read, modify, and write files."""
    # Arrange
    test_file = "C:\\Test_Workspace\\test.py"
    original_content = "def hello():\n    pass"
    
    # Act
    agent.write_file(test_file, original_content)
    content = agent.read_file(test_file)
    agent.edit_file(test_file, "def hello():\n    print('Hi')")
    new_content = agent.read_file(test_file)
    
    # Assert
    assert content == original_content
    assert "print('Hi')" in new_content
    assert agent.validate_syntax(new_content)
```

### End-to-End Tests
Test complete user flows:

```javascript
// tests/e2e/gestureToAction.test.js
describe('Gesture to Action Flow', () => {
  it('should detect gesture and update UI', async () => {
    // Start app
    await page.goto('http://localhost:3000');
    
    // Simulate hand gesture
    await page.evaluate(() => {
      window.simulateGesture('PINCH', { x: 100, y: 200 });
    });
    
    // Verify UI updated
    const element = await page.$('.active-gesture');
    expect(element).toBeTruthy();
  });
});
```

## Running Tests

### Python Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/unit/test_sandbox.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run in watch mode
ptw tests/

# Run specific test function
pytest tests/unit/test_sandbox.py::test_sandbox_allows_valid_paths -v

# Show print statements
pytest tests/ -s -v
```

### JavaScript Tests

```bash
# Run all tests
npm run test

# Run specific test file
npm run test gestureDetector.test.js

# Run with coverage
npm run test:coverage

# Run in watch mode
npm run test:watch

# Update snapshots
npm run test -- --updateSnapshot
```

### Coverage Analysis

```bash
# Python: Generate HTML coverage report
pytest tests/ --cov=src --cov-report=html
open htmlcov/index.html

# JavaScript: Generate coverage report
npm run test:coverage
open coverage/index.html

# Show coverage gaps
pytest tests/ --cov=src --cov-report=term-missing
```

## Test Structure Template

### Python (AAA Pattern)

```python
def test_descriptive_name():
    # ARRANGE - Set up test data
    input_value = "test input"
    expected_output = "expected result"
    
    # ACT - Execute the function being tested
    actual_output = function_under_test(input_value)
    
    # ASSERT - Verify the result
    assert actual_output == expected_output
```

### JavaScript (AAA Pattern)

```javascript
it('should do something specific', () => {
  // Arrange
  const input = { x: 1, y: 2 };
  const expected = 3;
  
  // Act
  const result = calculate(input);
  
  // Assert
  expect(result).toBe(expected);
});
```

## Edge Cases to Test

Always test:
- **Null/undefined input**: `None`, `null`, empty values
- **Boundary conditions**: Min/max values, empty lists
- **Error conditions**: Invalid input, missing files
- **Performance**: Large payloads, many iterations
- **Concurrency**: Multiple requests simultaneously
- **Recovery**: Error handling and cleanup

Example edge case tests:

```python
def test_empty_input():
    assert process([]) == []

def test_null_values():
    with pytest.raises(ValueError):
        process(None)

def test_large_payload():
    large_data = [i for i in range(10000)]
    result = process(large_data)
    assert len(result) == len(large_data)

def test_concurrent_access():
    import threading
    results = []
    threads = [threading.Thread(target=lambda: results.append(process(data))) 
               for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(results) == 10
```

## Mocking & Fixtures

### Python

```python
import pytest
from unittest.mock import Mock, patch

@pytest.fixture
def mock_websocket():
    """Mock WebSocket for testing."""
    return Mock()

@patch('requests.get')
def test_with_mocked_request(mock_get):
    mock_get.return_value.status_code = 200
    result = fetch_data()
    assert result is not None
```

### JavaScript

```javascript
jest.mock('axios');
import axios from 'axios';

beforeEach(() => {
  axios.get.mockResolvedValue({ data: { message: 'success' } });
});

it('should fetch data', async () => {
  const result = await fetchData();
  expect(result.message).toBe('success');
});
```

## Test Coverage Goals

- **Critical paths**: 100% coverage (sandbox, auth, data access)
- **Public API**: 90%+ coverage
- **Utilities**: 80%+ coverage
- **Overall target**: 80%+ for all modules

## Debugging Test Failures

```bash
# Show detailed output
pytest tests/ -vv -s

# Stop at first failure
pytest tests/ -x

# Show last N lines of output
pytest tests/ --tb=short

# Use debugger
pytest tests/ --pdb
```

JavaScript:
```bash
# Run with debugger
node --inspect-brk node_modules/.bin/jest

# Show detailed errors
npm run test -- --verbose
```

## Continuous Testing

```bash
# Run tests automatically on file changes
ptw tests/          # Python
npm run test:watch  # JavaScript

# Run tests before commit (via pre-commit hook)
pre-commit run --all-files
```

## Performance Testing

```python
import pytest
import time

def test_gesture_response_time():
    """Gesture detection should respond in <50ms."""
    start = time.time()
    detect_gesture(landmarks)
    elapsed = (time.time() - start) * 1000  # Convert to ms
    assert elapsed < 50, f"Response time {elapsed}ms exceeds limit"
```

---

**Next**: After writing tests, run full test suite and verify coverage is >80%.
