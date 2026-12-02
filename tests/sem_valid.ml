func fact(n) {
    if (n <= 1) { return 1; }
    return n * fact(n - 1);
}

let x = 5;
print(fact(x));
