import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

# 1. Dataset Load (Ye file main folder mein honi chahiye)
print("Loading Dataset...")
df = pd.read_csv('EMAFIS_Master_Dataset_Final.csv')

# 2. Features select karna (ID columns ko hata kar)
X = df.drop(['Call_ID', 'File_Name', 'Label'], axis=1).fillna(0)
y = df['Label']

# 3. Model Train karna
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# 4. Model Save karna
joblib.dump(model, 'final_master_model.pkl')
joblib.dump(X.columns.tolist(), 'model_features.pkl')

print("✅ Success! 'final_master_model.pkl' is ready in the main folder.")