#!/usr/bin/env python3
"""
Versión simplificada del test de Cortana - Función de suma básica
"""

def sumar_dos_numeros(a: float, b: float) -> float:
    """
    Suma dos números y devuelve el resultado.
    
    Args:
        a (float): Primer número
        b (float): Segundo número
        
    Returns:
        float: La suma de a y b
    """
    return a + b


if __name__ == "__main__":
    # Test rápido sin entrada interactiva
    print("=== Test Cortana - Función de Suma (versión simple) ===")
    
    # Casos de prueba
    test_cases = [
        (2, 3, 5),      # Enteros positivos
        (-1, 1, 0),     # Negativo y positivo
        (0, 0, 0),      # Ceros
        (3.5, 2.5, 6),  # Decimales
        (-5, -3, -8),   # Negativos
    ]
    
    all_passed = True
    
    for i, (a, b, expected) in enumerate(test_cases, 1):
        result = sumar_dos_numeros(a, b)
        passed = abs(result - expected) < 0.0001
        
        if passed:
            print(f"✓ Test {i}: {a} + {b} = {result}")
        else:
            print(f"✗ Test {i}: {a} + {b} = {result} (esperado: {expected})")
            all_passed = False
    
    print(f"\n{'✅ Todos los tests pasaron' if all_passed else '❌ Algunos tests fallaron'}")
    
    # Ejemplo de uso directo
    print(f"\nEjemplo: sumar_dos_numeros(10, 20) = {sumar_dos_numeros(10, 20)}")