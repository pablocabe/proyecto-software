class operations:
    
    def add(self, a: float, b: float) -> float:
        raise NotImplementedError("Falta implementar la suma en esta rama.")
        
    def subtract(self, a: float, b: float) -> float:
        raise NotImplementedError("Falta implementar la resta en esta rama.")
        
    def multiply(self, a: float, b: float) -> float:
        return (a * b)
        
    def divide(self, a , b):
        if b == 0:
            raise ZeroDivisionError("El divisor no puede ser cero.")
        else:
            return a / b;