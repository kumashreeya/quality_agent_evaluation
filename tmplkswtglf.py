def fibonacci_loop(n):
    a, b = 0, 1
    for _ in range(n):
        print(a, end=" ")
        a, b = b, a + b

# Print first 10 numbers
fibonacci_loop(10) # Output: 0 1 1 2 3 5 8 13 21 34