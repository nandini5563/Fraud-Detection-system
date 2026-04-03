import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

# 1. Dataset Load Karein
print("Loading Master Dataset for All Features...")
df = pd.read_csv('EMAFIS_Master_Dataset_Final.csv')

# 2. Hybrid Features Select Karein (Voice + Phone)
# Aapke dataset ke column names ke hisaab se:
features = [
    'Duration_Sec', 'Hour_of_Day', 'Frequency_24hr', 
    'Is_International', 'Spam_Report_Count',
    'MFCC_1', 'MFCC_2', 'MFCC_3', 'MFCC_4', 'MFCC_5', 
    'MFCC_6', 'MFCC_7', 'MFCC_8', 'MFCC_9', 'MFCC_10'
]

X = df[features]
y = df['Label']

# 3. Model Training
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

print("Training Universal Model (Voice + Phone + Metadata)...")
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# 4. Save Model to App Folder (Taaki backend use kar sake)
joblib.dump(model, 'app/final_master_model.pkl')
joblib.dump(features, 'app/model_features.pkl')

print("\n✅ Success: Hybrid Model trained for ALL features!")
print("Model saved in: app/final_master_model.pkl")