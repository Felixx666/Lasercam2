STYLESHEET =\
"""
/* ---------- base ---------- */
QWidget {
    background-color: #1e1f22;
    color: #dcdde1;
    selection-background-color: #4c8bf5;
    selection-color: #ffffff;
}
QToolTip {
    background-color: #2b2d31;
    color: #dcdde1;
    border: 1px solid #3c3f45;
    padding: 4px;
}

/* ---------- splitter ---------- */
QSplitter::handle { background-color: #1e1f22; }
QSplitter::handle:horizontal { width: 6px; }
QSplitter::handle:hover { background-color: #4c8bf5; }

/* ---------- settings scroll area ---------- */
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }

QScrollBar:vertical { background: #1e1f22; width: 10px; margin: 0; }
QScrollBar::handle:vertical {
    background: #3c3f45;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover { background: #4f535b; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    height: 0;
    background: none;
}
QWidget#settingsPanel,
QWidget#settingsPanel QWidget {
    font-size: 11pt;
}

/* ---------- group boxes ---------- */
QGroupBox {
    background-color: #2b2d31;
    border: 1px solid #3c3f45;
    border-radius: 8px;
    margin-top: 1.4em;
    padding: 8px 6px 6px 6px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 4px;
    color: #8fb4ff;
    font-weight: bold;
    background: transparent;
}
QGroupBox QLabel, QGroupBox QRadioButton, QGroupBox QCheckBox {
    background: transparent;
}

/* ---------- buttons ---------- */
QPushButton {
    background-color: #35373c;
    border: 1px solid #45484f;
    border-radius: 6px;
    padding: 5px 12px;
}
QPushButton:hover { background-color: #40434a; border-color: #5a5e66; }
QPushButton:pressed {
    background-color: #4c8bf5;
    border-color: #4c8bf5;
    color: #ffffff;
}
QPushButton:disabled {
    background-color: #2a2b2f;
    color: #6b6e75;
    border-color: #33353a;
}

QPushButton#pushButton_start_grabbing {
    background-color: #2f9e5b;
    border: 1px solid #36b468;
    color: #ffffff;
    font-weight: bold;
    padding: 10px 16px;
}
QPushButton#pushButton_start_grabbing:hover { background-color: #36b468; }
QPushButton#pushButton_start_grabbing[grabbing="true"] {
    background-color: #c0392b;
    border-color: #d9493a;
}
QPushButton#pushButton_start_grabbing[grabbing="true"]:hover {
    background-color: #d9493a;
}

QPushButton[markerColor="yellow"] { border-left: 4px solid #f1c40f; }
QPushButton[markerColor="green"]  { border-left: 4px solid #2ecc71; }
QPushButton[markerColor="blue"]   { border-left: 4px solid #3498db; }

/* ---------- spin boxes ---------- */
QSpinBox, QDoubleSpinBox {
    background-color: #1e1f22;
    border: 1px solid #45484f;
    border-radius: 5px;
    padding: 3px 6px;
}
QSpinBox:focus, QDoubleSpinBox:focus { border-color: #4c8bf5; }
QSpinBox:disabled, QDoubleSpinBox:disabled { color: #6b6e75; }

/* ---------- radio buttons & check boxes ---------- */
QRadioButton, QCheckBox { spacing: 8px; padding: 2px 0; }
QRadioButton::indicator, QCheckBox::indicator {
    width: 14px;
    height: 14px;
    background-color: #1e1f22;
    border: 1px solid #5a5e66;
}
QRadioButton::indicator { border-radius: 8px; }
QCheckBox::indicator { border-radius: 3px; }
QRadioButton::indicator:hover, QCheckBox::indicator:hover {
    border-color: #4c8bf5;
}
QRadioButton::indicator:checked {
    background-color: qradialgradient(cx:0.5, cy:0.5, radius:0.5,
                                      fx:0.5, fy:0.5,
                                      stop:0 #4c8bf5, stop:0.5 #4c8bf5,
                                      stop:0.6 #1e1f22, stop:1 #1e1f22);
    border-color: #4c8bf5;
}
QCheckBox::indicator:checked {
    background-color: #4c8bf5;
    border-color: #4c8bf5;
}

/* ---------- labels ---------- */
QLabel { background: transparent; }

/* ---------- value cards ---------- */
QFrame#valueCard {
    background-color: #2b2d31;
    border: 1px solid #3c3f45;
    border-radius: 8px;
}
QFrame#valueCard[axis="x"] { border-top: 3px solid #4c8bf5; }
QFrame#valueCard[axis="y"] { border-top: 3px solid #e67e22; }
QFrame#valueCard[axis="s"] { border-top: 3px solid #44C242; }


QLabel#valueTitle {
    color: #8b8e96;
    font-size: 11pt;
    text-transform: uppercase;
}
QLabel#valueNumber {
    color: #ffffff;
    font-family: "Consolas", "DejaVu Sans Mono", monospace;
    font-size: 26pt;
    font-weight: bold;
}
QLabel#valueNumber[fontSize="large"]  { font-size: 48pt; }
QLabel#valueNumber[fontSize="xlarge"] { font-size: 72pt; }

"""