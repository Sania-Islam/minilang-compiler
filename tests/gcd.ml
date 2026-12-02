func gcd(a, b) {
    while (b != 0) {
        let t = b;
        b = a % b;
        a = t;
    }
    return a;
}

print(gcd(48, 18));
print(gcd(17, 5));
