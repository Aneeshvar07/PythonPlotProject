import pandas as pd
import random

data = []

temperature = 25
pressure = 100
voltage = 12
current = 2

for i in range(1, 501):

    temperature += random.uniform(-3, 5)
    pressure += random.uniform(-10, 15)
    voltage += random.uniform(-0.5, 0.8)
    current += random.uniform(-0.2, 0.3)

    data.append([
        i,
        round(temperature, 2),
        round(pressure, 2),
        round(voltage, 2),
        round(current, 2)
    ])

df = pd.DataFrame(
    data,
    columns=[
        "Time",
        "Temperature",
        "Pressure",
        "Voltage",
        "Current"
    ]
)

df.to_csv("sensor_data_500.csv", index=False)

print("CSV Created Successfully")