from functions.get_file_content import get_file_content

print("Test: lorem.txt (should be truncated)")
lorem_result = get_file_content("calculator", "lorem.txt")
print(f"Length: {len(lorem_result)}")
print(lorem_result[-120:])  # Show last 120 chars to check truncation message
print()

print("Test: main.py")
print(get_file_content("calculator", "main.py")[:500])  # Print first 500 chars
print()


print("Test: pkg/calculator.py (full content)")
print(get_file_content("calculator", "pkg/calculator.py"))
print()

print("Test: /bin/cat (should error)")
print(get_file_content("calculator", "/bin/cat"))
print()

print("Test: pkg/does_not_exist.py (should error)")
print(get_file_content("calculator", "pkg/does_not_exist.py"))
