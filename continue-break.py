#!/usr/bin/env python3
"""
Continue-Break Judging Service
A multi-threaded program judging service that can handle up to 96 concurrent threads
for evaluating C/C++ programs against test cases.
"""

import os
import sys
import subprocess
import threading
import time
import psutil
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Tuple, Dict
import signal
import traceback

# Configuration
TIME_LIMIT = 2  # seconds
MEMORY_LIMIT = 256 * 1024 * 1024  # 256 MB in bytes
OUTPUT_LIMIT = 10 * 1024 * 1024  # 10 MB in bytes
MAX_THREADS = 96

# Judging results
AC = "AC"  # Accept
WA = "WA"  # Wrong Answer
TLE = "TLE"  # Time Limit Exceeded
MLE = "MLE"  # Memory Limit Exceeded
OLE = "OLE"  # Output Limit Exceeded
CE = "CE"  # Compile Error
RE = "RE"  # Runtime Error

class JudgeResult:
    def __init__(self, test_id: int, result: str, time_used: float = 0, memory_used: int = 0, message: str = ""):
        self.test_id = test_id
        self.result = result
        self.time_used = time_used
        self.memory_used = memory_used
        self.message = message

def read_test_cases(test_data_file: str) -> List[Tuple[str, str]]:
    """Read test cases from file. Each test case consists of input and expected output."""
    test_cases = []
    with open(test_data_file, 'r', encoding='utf-8') as f:
        content = f.read().strip()
    
    # Split by blank lines to separate test cases
    if not content:
        return []
        
    cases = content.split('\n\n')
    
    for case in cases:
        lines = case.strip().split('\n')
        if len(lines) >= 2:
            input_data = '\n'.join(lines[:-1]) + '\n'  # Ensure newline at end
            expected_output = lines[-1] + '\n'  # Add newline to match
            test_cases.append((input_data, expected_output))
    
    return test_cases

def compile_program(source_file: str, temp_dir: str) -> str:
    """Compile the C/C++ program and return the executable path."""
    # Determine file extension
    if source_file.endswith('.c'):
        compiler = 'gcc'
        extension = '.c'
    elif source_file.endswith('.cpp'):
        compiler = 'g++'
        extension = '.cpp'
    else:
        raise ValueError("Unsupported file extension. Use .c or .cpp")
    
    # Create executable name
    base_name = os.path.splitext(os.path.basename(source_file))[0]
    executable = os.path.join(temp_dir, base_name)
    
    # Compile command
    cmd = [compiler, '-O2', '-std=c11', source_file, '-o', executable]
    
    try:
        # Run compilation with timeout
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            timeout=30  # 30 second timeout for compilation
        )
        
        if result.returncode != 0:
            raise Exception(f"Compilation failed:\n{result.stderr}")
            
        return executable
    except subprocess.TimeoutExpired:
        raise Exception("Compilation timed out")
    except Exception as e:
        raise Exception(f"Compilation error: {str(e)}")

def run_program(executable: str, input_data: str, temp_dir: str) -> Tuple[str, int, float, int]:
    """Run the compiled program with given input and return output, return code, time, and memory."""
    
    # Create a temporary file for output
    output_file = os.path.join(temp_dir, 'output.txt')
    
    # Start timing
    start_time = time.time()
    
    try:
        # Run the program with input and capture output
        process = subprocess.Popen(
            [executable],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            preexec_fn=os.setsid if os.name != 'nt' else None  # For Unix-like systems
        )
        
        # Set up timeout and memory monitoring
        timeout = TIME_LIMIT + 1  # Add buffer for cleanup
        
        # Run with timeout
        stdout, stderr = process.communicate(input=input_data, timeout=timeout)
        
        # Calculate execution time
        end_time = time.time()
        time_used = end_time - start_time
        
        # Get memory usage (approximate)
        memory_used = 0
        try:
            # For Unix-like systems, get memory usage
            if hasattr(process, 'pid') and process.pid:
                try:
                    p = psutil.Process(process.pid)
                    memory_used = p.memory_info().rss
                except:
                    # Fallback to system-wide memory usage
                    memory_used = 0
        except:
            memory_used = 0
            
        return stdout, process.returncode, time_used, memory_used
        
    except subprocess.TimeoutExpired:
        # Kill the process if it times out
        try:
            if hasattr(process, 'pid') and process.pid:
                if os.name != 'nt':
                    os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                else:
                    process.terminate()
                process.wait(timeout=1)
        except:
            try:
                if os.name != 'nt':
                    os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                else:
                    process.kill()
            except:
                pass
        raise Exception("Time limit exceeded")
        
    except Exception as e:
        # Calculate execution time even if there's an error
        end_time = time.time()
        time_used = end_time - start_time
        raise Exception(f"Runtime error: {str(e)}")

def judge_single_test(source_file: str, test_case: Tuple[str, str], test_id: int, temp_dir: str) -> JudgeResult:
    """Judge a single test case."""
    try:
        input_data, expected_output = test_case
        
        # Compile the program
        executable = compile_program(source_file, temp_dir)
        
        # Run the program
        output, return_code, time_used, memory_used = run_program(executable, input_data, temp_dir)
        
        # Check for output limit exceeded
        if len(output) > OUTPUT_LIMIT:
            return JudgeResult(test_id, OLE, time_used, memory_used, f"Output size {len(output)} exceeds limit {OUTPUT_LIMIT}")
        
        # Check for memory limit exceeded
        if memory_used > MEMORY_LIMIT:
            return JudgeResult(test_id, MLE, time_used, memory_used, f"Memory usage {memory_used} exceeds limit {MEMORY_LIMIT}")
        
        # Check for time limit exceeded
        if time_used > TIME_LIMIT:
            return JudgeResult(test_id, TLE, time_used, memory_used, f"Time usage {time_used:.3f}s exceeds limit {TIME_LIMIT}s")
        
        # Check for runtime error
        if return_code != 0:
            return JudgeResult(test_id, RE, time_used, memory_used, f"Runtime error (exit code {return_code})")
        
        # Check for correct answer
        if output.strip() == expected_output.strip():
            return JudgeResult(test_id, AC, time_used, memory_used)
        else:
            return JudgeResult(test_id, WA, time_used, memory_used, f"Expected: {expected_output.strip()}, Got: {output.strip()}")
            
    except Exception as e:
        error_msg = str(e)
        if "Compilation failed" in error_msg or "Compilation error" in error_msg:
            return JudgeResult(test_id, CE, 0, 0, error_msg)
        elif "Time limit exceeded" in error_msg:
            return JudgeResult(test_id, TLE, TIME_LIMIT, 0, error_msg)
        else:
            return JudgeResult(test_id, RE, 0, 0, error_msg)

def main():
    """Main function to handle command line arguments and run the judging service."""
    if len(sys.argv) != 3:
        print("Usage: continue-break <program> <test_data>")
        sys.exit(1)
    
    program_file = sys.argv[1]
    test_data_file = sys.argv[2]
    
    # Check if files exist
    if not os.path.exists(program_file):
        print(f"Error: Program file '{program_file}' not found")
        sys.exit(1)
    
    if not os.path.exists(test_data_file):
        print(f"Error: Test data file '{test_data_file}' not found")
        sys.exit(1)
    
    # Read test cases
    try:
        test_cases = read_test_cases(test_data_file)
        if not test_cases:
            print("Error: No test cases found in test data file")
            sys.exit(1)
    except Exception as e:
        print(f"Error reading test data: {str(e)}")
        sys.exit(1)
    
    print(f"Running {len(test_cases)} test cases with up to {MAX_THREADS} threads...")
    
    # Create temporary directory for compilation
    with tempfile.TemporaryDirectory() as temp_dir:
        # Use ThreadPoolExecutor for parallel processing
        with ThreadPoolExecutor(max_workers=min(MAX_THREADS, len(test_cases))) as executor:
            # Submit all test cases
            future_to_test = {
                executor.submit(judge_single_test, program_file, test_case, i+1, temp_dir): i+1 
                for i, test_case in enumerate(test_cases)
            }
            
            # Collect results as they complete
            results = []
            for future in as_completed(future_to_test):
                test_id = future_to_test[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    print(f"Error processing test case {test_id}: {str(e)}")
                    results.append(JudgeResult(test_id, RE, 0, 0, str(e)))
        
        # Sort results by test ID
        results.sort(key=lambda x: x.test_id)
        
        # Print results
        for result in results:
            if result.result == AC:
                print(f"Test {result.test_id}: {result.result}")
                print(f"  Time: {result.time_used:.3f}s, Memory: {result.memory_used//1024}KB")
            elif result.result == WA:
                print(f"Test {result.test_id}: {result.result}")
                print(f"  {result.message}")
            else:
                print(f"Test {result.test_id}: {result.result}")
                if result.message:
                    print(f"  {result.message}")

if __name__ == "__main__":
    main()
