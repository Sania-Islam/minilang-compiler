
// Function test
func fact(n) {
    if (n <= 1) {
        return 1;
    } else {
        return n * fact(n - 1);
    }
}

// Variable test
let x = 5;
let y = 10;

// Arithmetic test
let result = x + y * 2;

// Print test
print(result);

// While test
while (x < 10) {
    x = x + 1;
}

print(fact(x));
