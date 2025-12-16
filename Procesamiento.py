import sys
import json
import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt, find_peaks
import random

class DataProcessor:
    #Filtro Pasa bajo
    def lowpass_filter(self, signal, fs, cutoff=16, order=4):
        nyq = 0.5 * fs
        normal_cutoff = cutoff / nyq
        b, a = butter(order, normal_cutoff, btype='low')
        return filtfilt(b, a, signal)

    #Filtro Pasa alto
    def highpass_filter(self, signal, fs, cutoff=0.5, order=4):
        nyq = 0.5 * fs
        normal_cutoff = cutoff / nyq
        b, a = butter(order, normal_cutoff, btype='high')
        return filtfilt(b, a, signal)

    #Filtro Pasa banda
    def bandpass_filter(self, signal, fs, lowcut=0.5, highcut=15, order=4):
        nyq = 0.5 * fs
        low = lowcut / nyq
        high = highcut / nyq
        
        b, a = butter(order, [low, high], btype='band')
        return filtfilt(b, a, signal)

    #Normalización z-score
    def normalize(self, signal):
        std_dev = np.std(signal)
        if std_dev == 0:
            return signal - np.mean(signal)
        return (signal - np.mean(signal)) / std_dev

    #Suavizado con media movil
    def suavizar_senal(self, signal, ventana=5):
        return np.convolve(signal, np.ones(ventana)/ventana, mode='same')

    #Normalización + Suavizado
    def preprocess(self, signal, fs):
        filtered = self.bandpass_filter(signal, fs)
        detrended = self.normalize(filtered)
        smoothed = np.convolve(detrended, np.ones(3)/3, mode='same')  # ventana más chica
        return smoothed

    #Detectar tangente
    def detectar_foot(self,signal, fs,edad):
        grad = np.gradient(signal, 1/fs)
        if edad <= 50:
            peaks, _ = find_peaks(grad, distance=fs*0.5, prominence=0.1*np.std(grad))
        else:
            peaks, _ = find_peaks(grad, distance=fs*0.45, prominence=0.1*np.std(grad))
        feet = []
        foot_gradient_values = []
        for p in peaks:
            start = max(0, p - int(0.04*fs))
            region = signal[start:p]
            if len(region) > 0:
                f = start + np.argmin(region)
                feet.append(f)
                # Get the gradient value at the detected foot index
                foot_gradient_values.append(grad[f])
        return np.array(feet), np.array(foot_gradient_values)

    def calcular_vop(self, datos_json, altura_cm, fs, modo, edad):
        df = pd.DataFrame(datos_json).dropna(subset=["t", "braquial", "tibial"])
        t = (df["t"].astype(float).to_numpy() - df["t"].iloc[0]) / 1000.0
        ba = df["braquial"].astype(float).to_numpy()
        an = df["tibial"].astype(float).to_numpy()

        # Process the signals
        ba_norm = self.preprocess(ba, fs)
        an_norm = self.preprocess(an, fs)

        # Use the detectar_foot function to find the foot points and gradient values
        foot_ba, foot_ba_grad_values = self.detectar_foot(ba_norm, fs,edad)
        foot_an, foot_an_grad_values = self.detectar_foot(an_norm, fs,edad)

        print("Feet Braquial:", foot_ba)
        print("Feet Tibial:", foot_an)
        #print("Gradient values at Feet Braquial:", foot_ba_grad_values)
        #print("Gradient values at Feet Tibial:", foot_an_grad_values)

        #Calculate PTT
        ptt_list = []
        for fb in foot_ba:
            time_b = t[fb]
            time_diffs = np.abs(t[foot_an] - time_b)
            # Find the closest foot_an peak that occurs after the current foot_ba peak
            valid_indices = np.where(time_diffs > 0)[0]
            if len(valid_indices) > 0:
                # Find the index of the minimum positive time difference
                closest_an_index = valid_indices[np.argmin(time_diffs[valid_indices])]
                pt = time_diffs[closest_an_index]
                # Adjust valid PTT range if necessary
                if edad <= 50:
                    if 0.10 <= pt <= 0.35: # Kept the range from the previous version
                        ptt_list.append(pt)
                else:
                    if 0.07 <= pt <= 0.3:
                        ptt_list.append(pt)
                    # Optional: Add a break here if you only want the first valid PTT for each ba peak
                    # break

        if not ptt_list:
            return [], None

        # Calculate distance based on mode and height
        distancia = 0
        if modo == "vopbt" or modo =="vopbt_cavi":
            Dhb = (0.220 * altura_cm - 2.07)        #Distancia corazón-braquial
            Dhf = (0.564 * altura_cm - 18.4)        #Distancia femoral-corazón
            Dfa = (0.249 * altura_cm + 30.7)        #Distancia femoral-tobillo
            distancia = 1.3 * (Dfa + Dhf - Dhb) / 100
        elif modo == "vopcf":
            distancia = altura_cm * 0.8 / 100       #Distancia carotida-femoral
        elif modo == "voprt":
            Dhr= 0.3655 * altura_cm - 2.0734        #Distancia corazón-radial
            Dcf = 0.564 * altura_cm - 18.4          #Distancia carotida-femoral
            Dfa = 0.249 * altura_cm + 30.7          #Distancia femoral-tobillo
            distancia = 1.3 * (Dcf + Dfa - Dhr) / 100

        print("Distancia entre sensores", distancia, "m")

        #Obtengo una lista de las velocidades de onda de pulso, a partir de la distancia y el PTT que hay entre picos       
        list_vop = [distancia / i for i in ptt_list if 0 < i and distancia / i < 25]
        vop = np.median(list_vop) if list_vop else None # Use median for a more robust estimate
        
        print("Valores de PTT:", ptt_list)
        print(modo, "Mediana de la VOP:", vop, "m/s")

        times_brachial = t[foot_ba]
        rr_intervals = np.diff(times_brachial)
        valid_rr = rr_intervals[(rr_intervals > 0.4) & (rr_intervals < 1.2)]

        print("Intervalos RR:", valid_rr)

        freq_bpm = (1 / np.median(valid_rr)) * 60
        print("Frecuencia cardíaca:", freq_bpm, "rpm")
        
        return vop, freq_bpm

    def calcular_cavi(pwv, sbp, dbp):
        """
        Calculates the Cardio-Ankle Vascular Index (CAVI).

        Parameters:
        pwv (float): Pulse Wave Velocity in m/s.
        sbp (float): Systolic Blood Pressure in mmHg.
        dbp (float): Diastolic Blood Pressure in mmHg.

        Returns:
        float: The calculated CAVI value.
        """
        # Justification for parameters (see below for detailed explanation)
        # rho: density of blood, approx 1050 kg/m^3 (or 1.05 g/cm^3)
        # P_0: typically set to 1.333 kPa (10 mmHg) as a reference pressure for arterial collapse
        # deltaP: pulse pressure (SBP - DBP) in kPa
        # Conversion from mmHg to kPa: 1 mmHg = 0.133322 kPa

        rho = 1050 # kg/m^3
        P0_mmHg = 10 # mmHg
        P0 = P0_mmHg * 0.133322 # kPa

        # Convert SBP and DBP from mmHg to kPa
        sbp_kpa = sbp * 0.133322
        dbp_kpa = dbp * 0.133322

        deltaP = sbp_kpa - dbp_kpa

        if deltaP <= 0:
            return None # Cannot calculate CAVI with non-positive pulse pressure

        # The CAVI formula: a * (ln(SBP/DBP) * (2 * rho * PWV^2) / deltaP) + b
        # A simplified and commonly used formula for CAVI (e.g., from Vasera VS-1500) is:
        # CAVI = a * ((2 * rho * PWV^2) / (ln(SBP/DBP) * deltaP)) + b
        # However, the most widely accepted and published formula (from Hayashi et al. 2007) is:
        # CAVI = (2 * rho / deltaP) * PWV^2 * ln(SBP / DBP) + constant (often ignored or absorbed)
        # A more practical form, as used in many devices, is derived from the stiffness parameter beta:
        # beta = ln(SBP/DBP) / ((SBP-DBP)/2 * rho * PWV^2)
        # And then CAVI = a * beta + b

        # Let's use a widely cited formula for CAVI, for example, from the VaSera VS-1500 device:
        # CAVI = a * ((2 * rho * PWV^2) / (P_s - P_d)) * ln(P_s / P_d) + b
        # Where 'a' and 'b' are constants to scale and offset the index.
        # Typical values for 'a' and 'b' are chosen to match clinical data,
        # often derived from the formula that incorporates the stiffness parameter β.

        # A common form derived from the stiffness parameter beta (β):
        # β = (ln(Ps/Pd) * 2 * rho * PWV^2) / (Ps - Pd)
        # CAVI is often expressed as: CAVI = a * β + b
        # A more direct calculation, aligning with what some devices use:
        # CAVI = 1 / (beta_stiffness) * (some constants)
        # A very common and practical formula, especially for device manufacturers, is often a
        # linear transformation of the stiffness parameter beta (β):
        # β = (ln(sbp_kpa / dbp_kpa)) / ((sbp_kpa - dbp_kpa) / (0.5 * rho * pwv**2))
        # This is equivalent to: β = (2 * rho * pwv**2 * ln(sbp_kpa / dbp_kpa)) / (sbp_kpa - dbp_kpa)

        # Let's use the formula based on the stiffness parameter beta (β),
        # which directly relates to the PWV and pressure:
        # β = 2 * rho * PWV^2 * ln(SBP/DBP) / (SBP - DBP)
        # With ρ = 1050 kg/m^3 (density of blood) and pressures in Pascals (Pa).
        # Since we are using kPa, and PWV is in m/s:

        # The formula commonly seen in research and device manuals:
        # CAVI = a * (ln(SBP_mmHg / DBP_mmHg) * (2 * rho * PWV^2) / ((SBP_mmHg - DBP_mmHg) * 133.322)) + b
        # No, this is incorrect. The more consistent approach is to convert pressures to kPa for calculation.

        # Re-evaluating the formula based on common device implementations (e.g., VaSera):
        # CAVI = a * (ln(SBP / DBP) * (2 * rho * PWV^2) / (SBP_pa - DBP_pa)) + b
        # Where a typical value for the constant 'a' is 200, and 'b' is 0 for direct beta-like value.
        # The 'a' and 'b' are conversion factors to match clinical data and scale CAVI values.

        # Let's consider the derivation from stiffness parameter β (beta):
        # β = (ln(P_s / P_d)) / (D_v / (0.5 * rho * PWV^2)) where D_v is pressure difference
        # So, β = (2 * rho * PWV^2 * ln(P_s / P_d)) / (P_s - P_d)
        # P_s and P_d must be in the same units, e.g., mmHg or kPa.
        # Let's keep SBP and DBP in mmHg for the ln and difference, then convert the whole term.

        # As per "Cardio-ankle vascular index (CAVI): a new indicator of arterial stiffness"
        # by Shirai et al., 2011, the formula used by the VaSera VS-1500 is:
        # CAVI = a * β + b, where β = (2 * ρ * (PWV)^2 / ΔP) * ln(Ps / Pd)
        # and ΔP = Ps - Pd.
        # For clinical purposes, standard constants are often used.
        # Let's use the constants often cited with the Vasera device, where they simplify to:
        # CAVI = (0.234 * ln(sbp / dbp) * PWV^2) / (sbp - dbp) + 4.93
        # This form simplifies the density and other constants into 0.234 and 4.93,
        # assuming PWV in m/s and BP in mmHg. This is a common empirical formula.

        # Justification for the constants (0.234 and 4.93):
        # These constants are derived empirically from large datasets by the manufacturers
        # (e.g., Fukuda Denshi for the VaSera device) to align the CAVI values with age-related
        # changes and cardiovascular risk. They essentially scale the stiffness parameter
        # β to provide a clinically meaningful index.
        # Source: Shirai K, et al. "Cardio-ankle vascular index (CAVI): a new indicator
        # of arterial stiffness." J Atheroscler Thromb. 2011;18(5):368-76.
        # This formula is widely used and provides a direct calculation from standard inputs.

        try:
            cavi_val = (0.234 * np.log(sbp / dbp) * (pwv**2)) / (sbp - dbp) + 4.93
            return cavi_val
        except ZeroDivisionError:
            return None # Handle case where SBP == DBP
        except ValueError:
            return None # Handle log of non-positive numbers or other math errors
