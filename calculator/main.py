from src.calculator import operations

def run():
    calc = operations()
    
    while True:
        print("\n--- Calculadora ---")
        print("1. Sumar")
        print("2. Restar")
        print("3. Multiplicar")
        print("4. Dividir")
        print("0. Salir")
        
        option = input("Elige una opción (1/2/3/4): ")
        
        if option == "0":
            print("Saliendo...")
            break
            
        if option not in ["1", "2", "3", "4"]:
            print("Opción inválida.")
            continue
        try:
            num1 = float(input("Ingresa el primer número: "))
            num2 = float(input("Ingresa el segundo número: "))
            match option:
                case "1":
                   res = calc.add(num1, num2)
                   print(f"Resultado de la suma: {res}")
                case "2":
                    res = calc.subtract(num1, num2)
                    print(f"Resultado de la resta: {res}")
                case "3":
                    res = calc.multiply(num1, num2)
                    print(f"Resultado de la suma: {res}")    
                case "4":
                    res = calc.divide(num1, num2)
                    print(f"Resultado de la división: {res}")
        except ZeroDivisionError:
            print("No se puede dividir por cero.")
        except ValueError:
            print("Error: Ingresa solo números.")

if __name__ == "__main__": 
    run()