# Continue-Break Judging Service

A multi-threaded program judging service that can handle up to 96 concurrent threads for evaluating C/C++ programs against test cases.

## Features

- **Multi-threaded Processing**: Up to 96 concurrent threads for parallel test case evaluation
- **Comprehensive Judging**: Supports all standard judging results:
  - **AC** (Accept) - Correct solution
  - **WA** (Wrong Answer) - Incorrect output
  - **TLE** (Time Limit Exceeded) - Execution exceeded time limit
  - **MLE** (Memory Limit Exceeded) - Memory usage exceeded limit
  - **OLE** (Output Limit Exceeded) - Output size exceeded limit
  - **CE** (Compile Error) - Compilation failed
  - **RE** (Runtime Error) - Runtime error during execution
- **Resource Management**: Enforces time, memory, and output limits
- **Parallel Processing**: Efficiently processes multiple test cases simultaneously

## Requirements

- Python 3.x
- MinGW Pack (for C/C++ compilation)
- `psutil` library (for memory monitoring)

## Installation

1. Ensure Python 3 is installed
2. Install required dependencies:
   ```bash
   pip install psutil
   ```
3. Make sure MinGW Pack is properly installed and accessible in your PATH

## Usage

```bash
continue-break <program> <test_data>
```

### Arguments

- `<program>`: Path to the C/C++ source file (`.c` or `.cpp`)
- `<test_data>`: Path to the test data file

### Test Data Format

The test data file should contain test cases separated by blank lines. Each test case consists of:
1. Input data (multiple lines)
2. Expected output (single line)

Example test data file:
```
1 2
3

1 2
3

5 7
12

5 7
12
```

## How It Works

1. **Compilation**: The program is compiled using `gcc` (for `.c` files) or `g++` (for `.cpp` files)
2. **Execution**: Each test case is run with the specified input
3. **Judging**: Results are evaluated against time, memory, and output limits
4. **Reporting**: Results are displayed in the format: `Test <id>: <result>`

## Configuration

The judging service can be configured by modifying these constants in the source code:

- `TIME_LIMIT`: Maximum execution time in seconds (default: 2)
- `MEMORY_LIMIT`: Maximum memory usage in bytes (default: 256 MB)
- `OUTPUT_LIMIT`: Maximum output size in bytes (default: 10 MB)
- `MAX_THREADS`: Maximum number of concurrent threads (default: 96)

## Example

```bash
# For a C program
continue-break solution.c test_cases.txt

# For a C++ program
continue-break solution.cpp test_cases.txt
```

## Output Format

For each test case, the program outputs:
```
Test 1: AC
  Time: 0.001s, Memory: 128KB

Test 2: WA
  Expected: 10, Got: 15

Test 3: TLE
  Time usage 2.100s exceeds limit 2s
```

## Error Handling

The service handles various error conditions:
- Compilation errors (CE)
- Runtime errors (RE)
- Time limit exceeded (TLE)
- Memory limit exceeded (MLE)
- Output limit exceeded (OLE)
- Wrong answers (WA)
- Correct answers (AC)

## License

This project is licensed under the MIT License.
