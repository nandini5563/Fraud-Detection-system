import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

# 1. Load your Master Dataset
df = pd.read_csv('EMAFIS_Master_Dataset_Final.csv')

# 2. Feature Engineering for Voice & Phone
# Hum un columns ko select karenge jo Kartik ki repo mein 'data/audio' aur 'data/calls' ke liye hain
# Features: MFCC_Mean (Audio), Call_Duration (Phone), Sentiment_Score (Text)
features = [
    'MFCC_1', 'MFCC_2', 'MFCC_3', 'Call_Duration', 
    'Frequency_of_Calls', 'Suspicious_Keywords_Count'
]

X = df[features].fillna(0)
y = df['Label'] # 1 for Scam, 0 for Safe

# 3. Hybrid Training
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
hybrid_model = RandomForestClassifier(n_estimators=150, random_state=42)
hybrid_model.fit(X_train, y_train)

# 4. Save the "Universal" Model
joblib.dump(hybrid_model, 'app/final_hybrid_model.pkl')
joblib.dump(features, 'app/hybrid_features.pkl')

print("✅ Hybrid Training Complete! Voice, Phone aur Text sab features include ho gaye hain.")