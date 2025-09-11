num=int(input("enter a numerator"))
den = int(input("enter denominator"))
try:
    print("the division is",num/den)
except:
    print("Error: division by zero is not allowed")