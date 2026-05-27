import numpy as np
from scipy.optimize import minimize

# =========================================================
# 1. DATOS OBJETIVO (Tus inputs)
# =========================================================
# Frecuencias visuales de los picos del modulo de la impedancia (en Hz)
f_r_target = 4.309e6     
f_a_target = 4.351e6     

# Magnitudes visuales de los picos del modulo de la impedancia (en Ohmios)
Z_r_target = 700087.0822823418      # El mínimo de impedancia medido
Z_a_target = 848787.0876892671    # El máximo de impedancia medido

# El offset del cableado/pistas (extraído del asintotismo a alta frecuencia)
R_s = 0.0 # <-- INTRODUCE AQUÍ TU VALOR MEDIDO 

# Parámetros conocidos/calculados previamente
C_0 = 4.77e-14            # Capacitancia estática (Faradios)

# A partir de la parte real de los picos de Admitancia y Impedancia
f_r_real = 4.328E6
f_a_real = 4.332E6
Y_r_real = 2.629581542741945E-7 

# Initial values
R_m = 1 / Y_r_real
C_m = C_0 * ((f_a_real / f_r_real)**2 - 1)
L_m = 1.0 / ((2 * np.pi * f_r_real)**2 * C_m)
R_0 = Z_a_target * 1.1 # Un poco por encima del máximo para darle margen al solver

# =========================================================
# 2. FUNCIONES BASE DEL CIRCUITO (Actualizado con Rs)
# =========================================================
def calcular_modulo_Z(f, C_m, L_m, R_0, R_m, C_0, R_s):
    w = 2 * np.pi * f
    X_m = w * L_m - (1.0 / (w * C_m))
    Y_m = 1.0 / (R_m + 1j * X_m)
    Y_0 = (1.0 / R_0) + 1j * (w * C_0)
    
    # Rs entra en serie con el tanque completo
    Z_total = R_s + (1.0 / (Y_m + Y_0))
    return np.abs(Z_total)

def encontrar_picos(C_m, L_m, R_0, R_m, C_0, R_s):
    f_r_vec = np.linspace(f_r_target * 0.95, f_r_target * 1.05, 2000)
    f_a_vec = np.linspace(f_a_target * 0.95, f_a_target * 1.05, 2000)
    
    Z_r_zone = calcular_modulo_Z(f_r_vec, C_m, L_m, R_0, R_m, C_0, R_s)
    Z_a_zone = calcular_modulo_Z(f_a_vec, C_m, L_m, R_0, R_m, C_0, R_s)
    
    return (f_r_vec[np.argmin(Z_r_zone)], np.min(Z_r_zone), 
            f_a_vec[np.argmax(Z_a_zone)], np.max(Z_a_zone))

# =========================================================
# 3. BUCLE INTERNO: Alineación estricta de Frecuencias
# =========================================================
def recalcular_Cm_Lm(R_m, R_0, C_m_guess, L_m_guess, R_s):
    def coste_frecuencia(params):
        c, l = params
        if c <= 0 or l <= 0: return 1e9
        
        fr_sim, _, fa_sim, _ = encontrar_picos(c, l, R_0, R_m, C_0, R_s)
        return ((fr_sim - f_r_target)/f_r_target)**2 + ((fa_sim - f_a_target)/f_a_target)**2
    
    res = minimize(coste_frecuencia, [C_m_guess, L_m_guess], method='Nelder-Mead')
    return res.x[0], res.x[1]

# =========================================================
# 4. TU BUCLE EXTERNO: Control iterativo de Amplitudes
# =========================================================
print("Iniciando tu algoritmo de corrección anidada...")

tolerancia = 0.0000001
iteraciones = 0
max_iter = 5000

while iteraciones < max_iter:
    iteraciones += 1
    
    # 1. ALINEAR
    C_m, L_m = recalcular_Cm_Lm(R_m, R_0, C_m, L_m, R_s)
    
    # 2. MEDIR
    _, Z_r_sim, _, Z_a_sim = encontrar_picos(C_m, L_m, R_0, R_m, C_0, R_s)
    
    # 3. COMPROBAR ERROR
    error_Zr = abs(Z_r_sim - Z_r_target) / Z_r_target
    error_Za = abs(Z_a_sim - Z_a_target) / Z_a_target
    
    print(f"Iter {iteraciones} | Z_r sim: {Z_r_sim:.1f} (Tgt: {Z_r_target}) | Z_a sim: {Z_a_sim:.0f} (Tgt: {Z_a_target})")
    
    if error_Zr < tolerancia or error_Za < tolerancia:
        print("\n¡CONVERGENCIA ALCANZADA! Los 4 picos coinciden dentro del margen.")
        break
        
    # 4. MODIFICAR Rm y R0
    factor_correccion_Rm = Z_r_target / Z_r_sim
    R_m = R_m * factor_correccion_Rm
    
    factor_correccion_R0 = Z_a_target / Z_a_sim
    R_0 = R_0 * factor_correccion_R0

# =========================================================
# 5. RESULTADOS
# =========================================================
print("\nParámetros finales extraídos:")
print(f"R_m = {R_m:.2f} Ohmios")
print(f"C_m = {C_m:.5e} F")
print(f"L_m = {L_m:.5e} H")
print(f"R_0 = {R_0:.2f} Ohmios")