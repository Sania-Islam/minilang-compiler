func grade(score) {
    if (score >= 90) { return 4; }
    else if (score >= 80) { return 3; }
    else if (score >= 70) { return 2; }
    else { return 1; }
}

print(grade(95));
print(grade(85));
print(grade(72));
print(grade(10));
