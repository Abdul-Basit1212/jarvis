def fibonacci(n):
    fib_list = []
    a, b = 0, 1
    while len(fib_list) < n:
        fib_list.append(a)
        a, b = b, a + b
    return fib_list

if __name__ == "__main__":
    n_terms = 10
    print(f"Fibonacci series with {n_terms} terms:")
    print(fibonacci(n_terms))