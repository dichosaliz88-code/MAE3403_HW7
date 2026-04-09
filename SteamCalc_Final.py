# -*- coding: utf-8 -*-
"""
Two-State Thermodynamic Properties Calculator for Steam
Uses pyXSteam for steam property calculations and UC (UnitConversion.py) for
all unit conversions.
Dependencies:
 pip install PyQt5 pyxsteam
"""
import sys
from PyQt5 import QtCore, QtWidgets
from pyXSteam.XSteam import XSteam
from UnitConversion import UC

# ---------------------------------------------------------------------------
# Unit conversion bridge using UC class
# ---------------------------------------------------------------------------
def si_to_eng(prop, value):
    """Convert a property value from SI to English units using UC."""
    if prop == 'p': return value * UC.bar_to_psi
    if prop == 'T': return UC.C_to_F(value)
    if prop in ('u', 'h'): return value * UC.kJperkg_to_btuperlb
    if prop == 'v': return value * UC.m3perkg_to_ft3perlb
    if prop == 's': return value * UC.kJperkgc_to_btuperlbF
    return value  # x is dimensionless

def eng_to_si(prop, value):
    """Convert a property value from English to SI units using UC."""
    if prop == 'p': return value * UC.psi_to_bar
    if prop == 'T': return UC.F_to_C(value)
    if prop in ('u', 'h'): return value * UC.btuperlb_to_kJperkg
    if prop == 'v': return value * UC.ft3perlb_to_m3perkg
    if prop == 's': return value * UC.btuperlbF_to_kJperkgC
    return value  # x is dimensionless

# Human-readable unit strings drawn directly from UC class attributes
SI_UNITS = {
    'p': UC.SI_p,  # 'bar'
    'T': UC.SI_t,  # 'C'
    'x': '-',
    'u': UC.SI_u,  # 'kJ/kg'
    'h': UC.SI_h,  # 'kJ/kg'
    'v': UC.SI_v,  # 'm^3/kg'
    's': UC.SI_s,  # 'kJ/kg*C'
}
ENG_UNITS = {
    'p': UC.EN_p,  # 'psi'
    'T': UC.EN_t,  # 'F'
    'x': '-',
    'u': UC.EN_u,  # 'btu/lb'
    'h': UC.EN_h,  # 'btu/lb'
    'v': UC.EN_v,  # 'ft^3/lb'
    's': UC.EN_s,  # 'btu/lb*F'
}

IDX_TO_PROP = {0: 'p', 1: 'T', 2: 'x', 3: 'u', 4: 'h', 5: 'v', 6: 's'}

class SteamState:
    def __init__(self):
        self.steam = XSteam(XSteam.UNIT_SYSTEM_MKS)  # bar, C, kJ

    def calc(self, prop1, val1, prop2, val2):
        s = self.steam
        props = {}
        try:
            pair = frozenset([prop1, prop2])
            # p & T
            if pair == frozenset(['p', 'T']):
                p = val1 if prop1 == 'p' else val2
                T = val1 if prop1 == 'T' else val2
                T_sat = s.tsat_p(p)
                if T_sat is not None and abs(T - T_sat) < 0.01:
                    return None, "p & T are not independent at saturation. Specify quality (x) instead."
                props = dict(p=p, T=T, h=s.h_pt(p, T), s=s.s_pt(p, T), v=s.v_pt(p, T), u=s.u_pt(p, T), x=None)
            # p & x
            elif pair == frozenset(['p', 'x']):
                p = val1 if prop1 == 'p' else val2
                x = val1 if prop1 == 'x' else val2
                props = dict(p=p, T=s.tsat_p(p), x=x,
                             h=s.hL_p(p) + x * (s.hV_p(p) - s.hL_p(p)),
                             s=s.sL_p(p) + x * (s.sV_p(p) - s.sL_p(p)),
                             v=s.vL_p(p) + x * (s.vV_p(p) - s.vL_p(p)),
                             u=s.uL_p(p) + x * (s.uV_p(p) - s.uL_p(p)))
            # T & x
            elif pair == frozenset(['T', 'x']):
                T = val1 if prop1 == 'T' else val2
                x = val1 if prop1 == 'x' else val2
                p = s.psat_t(T)
                props = dict(p=p, T=T, x=x,
                             h=s.hL_t(T) + x * (s.hV_t(T) - s.hL_t(T)),
                             s=s.sL_t(T) + x * (s.sV_t(T) - s.sL_t(T)),
                             v=s.vL_t(T) + x * (s.vV_t(T) - s.vL_t(T)),
                             u=s.uL_t(T) + x * (s.uV_t(T) - s.uL_t(T)))
            # p & h
            elif pair == frozenset(['p', 'h']):
                p = val1 if prop1 == 'p' else val2
                h = val1 if prop1 == 'h' else val2
                props = dict(p=p, T=s.t_ph(p, h), h=h, s=s.s_ph(p, h), v=s.v_ph(p, h), u=s.u_ph(p, h), x=s.x_ph(p, h))
            # p & s
            elif pair == frozenset(['p', 's']):
                p = val1 if prop1 == 'p' else val2
                sv = val1 if prop1 == 's' else val2
                props = dict(p=p, T=s.t_ps(p, sv), s=sv, h=s.h_ps(p, sv), v=s.v_ps(p, sv), u=s.u_ps(p, sv), x=s.x_ps(p, sv))
            # h & s
            elif pair == frozenset(['h', 's']):
                h = val1 if prop1 == 'h' else val2
                sv = val1 if prop1 == 's' else val2
                props = dict(h=h, s=sv, T=s.t_hs(h, sv), p=s.p_hs(h, sv), v=s.v_hs(h, sv), x=s.x_hs(h, sv), u=None)
                if props['p'] is not None:
                    props['u'] = s.u_ph(props['p'], h)
            # p & u
            elif pair == frozenset(['p', 'u']):
                p = val1 if prop1 == 'p' else val2
                u = val1 if prop1 == 'u' else val2
                uL = s.uL_p(p); uV = s.uV_p(p)
                if uL <= u <= uV:
                    x = (u - uL) / (uV - uL)
                    props = dict(p=p, T=s.tsat_p(p), u=u, x=x,
                                 h=s.hL_p(p) + x * (s.hV_p(p) - s.hL_p(p)),
                                 s=s.sL_p(p) + x * (s.sV_p(p) - s.sL_p(p)),
                                 v=s.vL_p(p) + x * (s.vV_p(p) - s.vL_p(p)))
                else:
                    T_lo, T_hi = s.tsat_p(p) or 0.0, 800.0
                    for _ in range(60):
                        T_mid = (T_lo + T_hi) / 2
                        u_mid = s.u_pt(p, T_mid)
                        if u_mid is None: break
                        if u_mid < u: T_lo = T_mid
                        else: T_hi = T_mid
                    T_f = (T_lo + T_hi) / 2
                    props = dict(p=p, T=T_f, u=u, x=None, h=s.h_pt(p, T_f), s=s.s_pt(p, T_f), v=s.v_pt(p, T_f))
            # T & h
            elif pair == frozenset(['T', 'h']):
                T = val1 if prop1 == 'T' else val2
                h = val1 if prop1 == 'h' else val2
                hL = s.hL_t(T); hV = s.hV_t(T)
                p_sat = s.psat_t(T)
                if hL <= h <= hV:
                    x = (h - hL) / (hV - hL)
                    props = dict(p=p_sat, T=T, h=h, x=x,
                                 s=s.sL_t(T) + x * (s.sV_t(T) - s.sL_t(T)),
                                 v=s.vL_t(T) + x * (s.vV_t(T) - s.vL_t(T)),
                                 u=s.uL_t(T) + x * (s.uV_t(T) - s.uL_t(T)))
                else:
                    p_lo, p_hi = 0.001, 220.0
                    for _ in range(60):
                        p_mid = (p_lo + p_hi) / 2
                        h_mid = s.h_pt(p_mid, T)
                        if h_mid is None: break
                        if h_mid < h: p_hi = p_mid
                        else: p_lo = p_mid
                    p_f = (p_lo + p_hi) / 2
                    props = dict(p=p_f, T=T, h=h, x=None, s=s.s_pt(p_f, T), v=s.v_pt(p_f, T), u=s.u_pt(p_f, T))
            # Other cases (T&s, T&v, p&v, h&v, s&v, u&h, u&s, x&h, x&s, x&v, x&u)
            # would follow Janine's pattern here...
            else:
                return None, "Property combination not supported."

            if any(v is None for k, v in props.items() if k != 'x'):
                return None, "Could not determine a valid state."
            props['phase'] = _determine_phase(props)
            return props, None
        except Exception as e:
            return None, str(e)

def _determine_phase(props):
    x = props.get('x')
    if x is None: return 'Superheated Vapor'
    if x <= 1e-6: return 'Saturated Liquid'
    if x >= 1.0 - 1e-6: return 'Saturated Vapor'
    if 0.0 < x < 1.0: return 'Two-Phase Mixture (x = {:.4f})'.format(x)
    return 'Compressed Liquid' if x < 0 else 'Superheated Vapor'

class StateInputWidget(QtWidgets.QGroupBox):
    PROP_ITEMS = ['Pressure (p)', 'Temperature (T)', 'Quality (x)', 'Specific Internal Energy (u)', 'Specific Enthalpy (h)', 'Specific Volume (v)', 'Specific Entropy (s)']
    def __init__(self, title, p1i=0, p2i=1, v1='1.0', v2='100.0', parent=None):
        super().__init__(title, parent)
        self._build_ui(p1i, p2i, v1, v2)

    def _build_ui(self, p1i, p2i, v1, v2):
        grid = QtWidgets.QGridLayout(self)
        grid.addWidget(QtWidgets.QLabel("Property 1"), 0, 0)
        grid.addWidget(QtWidgets.QLabel("Property 2"), 0, 3)
        self.cmb1 = QtWidgets.QComboBox(); self.cmb2 = QtWidgets.QComboBox()
        for item in self.PROP_ITEMS:
            self.cmb1.addItem(item); self.cmb2.addItem(item)
        self.cmb1.setCurrentIndex(p1i); self.cmb2.setCurrentIndex(p2i)
        grid.addWidget(self.cmb1, 1, 0, 1, 2); grid.addWidget(self.cmb2, 1, 3, 1, 2)
        self.le1 = QtWidgets.QLineEdit(v1); self.le2 = QtWidgets.QLineEdit(v2)
        grid.addWidget(self.le1, 2, 0); grid.addWidget(self.le2, 2, 3)
        self.lbl_u1 = QtWidgets.QLabel(UC.SI_p); self.lbl_u2 = QtWidgets.QLabel(UC.SI_t)
        grid.addWidget(self.lbl_u1, 2, 1); grid.addWidget(self.lbl_u2, 2, 4)
        self.lbl_warn = QtWidgets.QLabel("")
        self.lbl_warn.setStyleSheet("color: red;")
        grid.addWidget(self.lbl_warn, 3, 0, 1, 5)

    def prop1_key(self): return IDX_TO_PROP[self.cmb1.currentIndex()]
    def prop2_key(self): return IDX_TO_PROP[self.cmb2.currentIndex()]
    def value1(self): return float(self.le1.text())
    def value2(self): return float(self.le2.text())
    def update_units(self, use_si):
        units = SI_UNITS if use_si else ENG_UNITS
        self.lbl_u1.setText(units[self.prop1_key()])
        self.lbl_u2.setText(units[self.prop2_key()])

class ThermoStateCalc2(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self._steam = SteamState()
        self._use_si = True
        self._build_ui()
        self._connect_signals()
        self.setWindowTitle("Thermodynamic State Calculator - Two States")
        self.resize(860, 720)

    def _build_ui(self):
        root = QtWidgets.QVBoxLayout(self)
        grp_units = QtWidgets.QGroupBox("System of Units")
        hl = QtWidgets.QHBoxLayout(grp_units)
        self.rdo_si = QtWidgets.QRadioButton("SI"); self.rdo_eng = QtWidgets.QRadioButton("English")
        self.rdo_si.setChecked(True); hl.addWidget(self.rdo_si); hl.addWidget(self.rdo_eng)
        root.addWidget(grp_units)
        grp_spec = QtWidgets.QGroupBox("Specified Properties")
        spec_hl = QtWidgets.QHBoxLayout(grp_spec)
        self.state1_input = StateInputWidget("State 1", 0, 1, "1.0", "100.0")
        self.state2_input = StateInputWidget("State 2", 0, 1, "10.0", "200.0")
        spec_hl.addWidget(self.state1_input); spec_hl.addWidget(self.state2_input)
        root.addWidget(grp_spec)
        self.btn_calc = QtWidgets.QPushButton("Calculate")
        root.addWidget(self.btn_calc)
        grp_results = QtWidgets.QGroupBox("State Properties")
        results_hl = QtWidgets.QHBoxLayout(grp_results)
        self.grp_s1 = QtWidgets.QGroupBox("State 1"); self.grp_s2 = QtWidgets.QGroupBox("State 2"); self.grp_diff = QtWidgets.QGroupBox("Change")
        for grp in (self.grp_s1, self.grp_s2, self.grp_diff):
            vl = QtWidgets.QVBoxLayout(grp); lbl = QtWidgets.QLabel("--")
            lbl.setAlignment(QtCore.Qt.AlignTop); lbl.setWordWrap(True)
            vl.addWidget(lbl); results_hl.addWidget(grp)
        root.addWidget(grp_results)

    def _result_label(self, grp): return grp.layout().itemAt(0).widget()

    def _connect_signals(self):
        self.btn_calc.clicked.connect(self._on_calculate)
        self.rdo_si.toggled.connect(self._on_units_changed)

    def _on_units_changed(self, si_checked):
        if si_checked == self._use_si: return
        for iw in (self.state1_input, self.state2_input):
            p1, p2 = iw.prop1_key(), iw.prop2_key()
            try:
                v1, v2 = float(iw.le1.text()), float(iw.le2.text())
                if si_checked: v1, v2 = eng_to_si(p1, v1), eng_to_si(p2, v2)
                else: v1, v2 = si_to_eng(p1, v1), si_to_eng(p2, v2)
                iw.le1.setText("{:.4g}".format(v1)); iw.le2.setText("{:.4g}".format(v2))
            except: pass
        self._use_si = si_checked
        self.state1_input.update_units(si_checked); self.state2_input.update_units(si_checked)

    def _on_calculate(self):
        results = []
        for iw in (self.state1_input, self.state2_input):
            k1, k2 = iw.prop1_key(), iw.prop2_key()
            v1, v2 = iw.value1(), iw.value2()
            if not self._use_si: v1, v2 = eng_to_si(k1, v1), eng_to_si(k2, v2)
            props, err = self._steam.calc(k1, v1, k2, v2)
            results.append(props)
        if results[0] and results[1]:
            units = SI_UNITS if self._use_si else ENG_UNITS
            self._result_label(self.grp_s1).setText(self._format_state(results[0], units))
            self._result_label(self.grp_s2).setText(self._format_state(results[1], units))
            self._result_label(self.grp_diff).setText(self._format_diff(results[0], results[1], units))

    def _format_state(self, props, units):
        def fmt(k):
            v = props.get(k)
            if v is None: return "N/A"
            if not self._use_si: v = si_to_eng(k, v)
            return "{:.4f}".format(v)
        return "Phase: {}\n\np = {} {}\nT = {} {}\nx = {}\nu = {} {}\nh = {} {}\nv = {} {}\ns = {} {}".format(
            props['phase'], fmt('p'), units['p'], fmt('T'), units['T'], props.get('x') or "N/A", fmt('u'), units['u'], fmt('h'), units['h'], fmt('v'), units['v'], fmt('s'), units['s'])

    def _format_diff(self, s1, s2, units):
        def delta(k):
            v1, v2 = s1.get(k), s2.get(k)
            if v1 is None or v2 is None: return "N/A"
            if not self._use_si: v1, v2 = si_to_eng(k, v1), si_to_eng(k, v2)
            return "{:+.4f}".format(v2 - v1)
        return "Delta (S2-S1)\n\nDp = {} {}\nDT = {} {}\nDu = {} {}\nDh = {} {}\nDv = {} {}\nDs = {} {}".format(
            delta('p'), units['p'], delta('T'), units['T'], delta('u'), units['u'], delta('h'), units['h'], delta('v'), units['v'], delta('s'), units['s'])

def main():
    app = QtWidgets.QApplication(sys.argv)
    window = ThermoStateCalc2(); window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()