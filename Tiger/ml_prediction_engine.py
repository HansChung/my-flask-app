"""
機器學習版本的落點預測引擎
使用 scikit-learn 進行預測
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, mean_squared_error, r2_score
import joblib
import os
from models import db
try:
    from models.prediction_models import (
        MockExamScore, AdmissionScore, Department, 
        ExamYear, StudentPrediction, ScoreConversion
    )
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from models.prediction_models import (
        MockExamScore, AdmissionScore, Department, 
        ExamYear, StudentPrediction, ScoreConversion
    )


class MLPredictionEngine:
    """機器學習預測引擎"""
    
    def __init__(self, model_type='random_forest', task_type='classification'):
        """
        初始化機器學習預測引擎
        
        Args:
            model_type: 模型類型 ('random_forest' 或 'gradient_boosting')
            task_type: 任務類型 ('classification' 分類錄取與否 或 'regression' 預測分數)
        """
        self.model_type = model_type
        self.task_type = task_type
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.model_path = 'models/ml_models/'
        os.makedirs(self.model_path, exist_ok=True)
        
    def _prepare_features(self, student_data, department_data, historical_data=None):
        """
        準備機器學習特徵
        
        Args:
            student_data: 學生資料（dict）
            department_data: 系所資料（dict）
            historical_data: 歷史資料（可選）
            
        Returns:
            numpy array: 特徵向量
        """
        features = []
        
        # 學生分數特徵
        features.append(student_data.get('total_score', 0))
        features.append(student_data.get('chinese_score', 0))
        features.append(student_data.get('english_score', 0))
        features.append(student_data.get('math_score', 0))
        features.append(student_data.get('social_score', 0))
        features.append(student_data.get('science_score', 0))
        
        # 系所特徵
        features.append(department_data.get('min_score', 0))
        features.append(department_data.get('max_score', 0))
        features.append(department_data.get('avg_score', 0))
        features.append(department_data.get('percentile_25', 0))
        features.append(department_data.get('percentile_50', 0))
        features.append(department_data.get('percentile_75', 0))
        features.append(department_data.get('admission_count', 0))
        
        # 分數差距特徵
        student_score = student_data.get('total_score', 0)
        features.append(student_score - department_data.get('min_score', 0))
        features.append(student_score - department_data.get('percentile_25', 0))
        features.append(student_score - department_data.get('percentile_50', 0))
        features.append(student_score - department_data.get('percentile_75', 0))
        features.append(student_score - department_data.get('max_score', 0))
        
        # 分數分布特徵
        iqr = department_data.get('percentile_75', 0) - department_data.get('percentile_25', 0)
        features.append(iqr)
        features.append(iqr / department_data.get('percentile_50', 1) if department_data.get('percentile_50', 0) > 0 else 0)
        
        # 競爭激烈程度（錄取人數/分數範圍）
        score_range = department_data.get('max_score', 0) - department_data.get('min_score', 1)
        if score_range > 0:
            features.append(department_data.get('admission_count', 0) / score_range)
        else:
            features.append(0)
        
        # 歷史趨勢特徵（如果有）
        if historical_data:
            features.append(historical_data.get('trend_slope', 0))
            features.append(historical_data.get('trend_r_squared', 0))
        else:
            features.extend([0, 0])
        
        return np.array(features).reshape(1, -1)
    
    def train_model(self, training_data):
        """
        訓練機器學習模型
        
        Args:
            training_data: 訓練資料（DataFrame），包含特徵和標籤
            必須包含 'features' 和 'label' 欄位
        """
        if len(training_data) < 10:
            raise ValueError("訓練資料不足，至少需要 10 筆資料")
        
        # 準備特徵和標籤
        X = np.array([f for f in training_data['features']])
        y = training_data['label'].values
        
        # 標準化特徵
        X_scaled = self.scaler.fit_transform(X)
        
        # 分割訓練和測試集
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42
        )
        
        # 選擇模型
        if self.task_type == 'classification':
            if self.model_type == 'random_forest':
                self.model = RandomForestClassifier(
                    n_estimators=100,
                    max_depth=10,
                    random_state=42,
                    n_jobs=-1
                )
            elif self.model_type == 'gradient_boosting':
                self.model = GradientBoostingClassifier(
                    n_estimators=100,
                    max_depth=5,
                    random_state=42
                )
        else:  # regression
            if self.model_type == 'random_forest':
                self.model = RandomForestRegressor(
                    n_estimators=100,
                    max_depth=10,
                    random_state=42,
                    n_jobs=-1
                )
            elif self.model_type == 'gradient_boosting':
                self.model = GradientBoostingRegressor(
                    n_estimators=100,
                    max_depth=5,
                    random_state=42
                )
        
        # 訓練模型
        self.model.fit(X_train, y_train)
        
        # 評估模型
        train_pred = self.model.predict(X_train)
        test_pred = self.model.predict(X_test)
        
        if self.task_type == 'classification':
            train_acc = accuracy_score(y_train, train_pred)
            test_acc = accuracy_score(y_test, test_pred)
            print(f"訓練準確度: {train_acc:.4f}")
            print(f"測試準確度: {test_acc:.4f}")
        else:
            train_r2 = r2_score(y_train, train_pred)
            test_r2 = r2_score(y_test, test_pred)
            train_rmse = np.sqrt(mean_squared_error(y_train, train_pred))
            test_rmse = np.sqrt(mean_squared_error(y_test, test_pred))
            print(f"訓練 R²: {train_r2:.4f}, RMSE: {train_rmse:.4f}")
            print(f"測試 R²: {test_r2:.4f}, RMSE: {test_rmse:.4f}")
        
        return self.model
    
    def predict(self, student_data, department_data, historical_data=None):
        """
        使用機器學習模型進行預測
        
        Args:
            student_data: 學生資料（dict）
            department_data: 系所資料（dict）
            historical_data: 歷史資料（可選）
            
        Returns:
            dict: 預測結果
        """
        if self.model is None:
            raise ValueError("模型尚未訓練，請先呼叫 train_model()")
        
        # 準備特徵
        features = self._prepare_features(student_data, department_data, historical_data)
        features_scaled = self.scaler.transform(features)
        
        # 預測
        if self.task_type == 'classification':
            # 分類任務：預測錄取機率
            probability = self.model.predict_proba(features_scaled)[0]
            prediction = self.model.predict(features_scaled)[0]
            
            return {
                'prediction': int(prediction),  # 0: 不錄取, 1: 錄取
                'probability': float(max(probability)),  # 錄取機率
                'probabilities': {
                    'not_admitted': float(probability[0]),
                    'admitted': float(probability[1])
                }
            }
        else:
            # 回歸任務：預測分數
            predicted_score = self.model.predict(features_scaled)[0]
            
            return {
                'predicted_score': float(predicted_score),
                'confidence_interval': self._calculate_confidence_interval(features_scaled)
            }
    
    def _calculate_confidence_interval(self, features_scaled, confidence=0.95):
        """
        計算預測的置信區間（僅適用於回歸任務）
        """
        if self.task_type != 'regression':
            return None
        
        # 使用樹狀模型的預測變異性估算置信區間
        predictions = []
        for tree in self.model.estimators_:
            pred = tree.predict(features_scaled)
            predictions.append(pred[0])
        
        predictions = np.array(predictions)
        mean_pred = np.mean(predictions)
        std_pred = np.std(predictions)
        
        # 95% 置信區間
        from scipy import stats
        margin = stats.t.ppf((1 + confidence) / 2, len(predictions) - 1) * std_pred
        
        return {
            'lower': float(mean_pred - margin),
            'upper': float(mean_pred + margin),
            'mean': float(mean_pred),
            'std': float(std_pred)
        }
    
    def save_model(self, filename):
        """儲存訓練好的模型"""
        model_file = os.path.join(self.model_path, f"{filename}_model.pkl")
        scaler_file = os.path.join(self.model_path, f"{filename}_scaler.pkl")
        
        joblib.dump(self.model, model_file)
        joblib.dump(self.scaler, scaler_file)
        
        print(f"模型已儲存至: {model_file}")
        print(f"標準化器已儲存至: {scaler_file}")
    
    def load_model(self, filename):
        """載入已訓練的模型"""
        model_file = os.path.join(self.model_path, f"{filename}_model.pkl")
        scaler_file = os.path.join(self.model_path, f"{filename}_scaler.pkl")
        
        if not os.path.exists(model_file):
            raise FileNotFoundError(f"找不到模型檔案: {model_file}")
        
        self.model = joblib.load(model_file)
        self.scaler = joblib.load(scaler_file)
        
        print(f"模型已載入: {model_file}")
    
    def prepare_training_data_from_db(self, exam_year_id, min_samples=50):
        """
        從資料庫準備訓練資料
        
        Args:
            exam_year_id: 考試年度ID
            min_samples: 最少需要的樣本數
            
        Returns:
            DataFrame: 訓練資料
        """
        # 查詢歷史預測記錄和實際結果
        # 這裡需要實際的錄取結果資料，如果沒有則無法訓練
        
        # 範例：從 AdmissionScore 和實際錄取結果建立訓練資料
        # 注意：這需要實際的錄取結果資料才能訓練
        
        training_records = []
        
        # 這裡應該查詢實際的錄取結果
        # 假設我們有學生的模擬考成績和實際錄取結果
        # 實際實作時需要根據真實資料調整
        
        return pd.DataFrame(training_records)


class MLScoreConverter:
    """使用機器學習進行分數轉換"""
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
    
    def train_conversion_model(self, mock_scores, actual_scores):
        """
        訓練分數轉換模型
        
        Args:
            mock_scores: 模擬考分數列表
            actual_scores: 對應的實際考試分數列表
        """
        from sklearn.ensemble import GradientBoostingRegressor
        
        X = np.array(mock_scores).reshape(-1, 1)
        y = np.array(actual_scores)
        
        X_scaled = self.scaler.fit_transform(X)
        
        self.model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            random_state=42
        )
        
        self.model.fit(X_scaled, y)
        
        # 評估
        predictions = self.model.predict(X_scaled)
        r2 = r2_score(y, predictions)
        rmse = np.sqrt(mean_squared_error(y, predictions))
        
        print(f"分數轉換模型 R²: {r2:.4f}, RMSE: {rmse:.4f}")
    
    def convert_score(self, mock_score):
        """
        轉換模擬考分數為實際考試分數
        
        Args:
            mock_score: 模擬考分數
            
        Returns:
            float: 預測的實際考試分數
        """
        if self.model is None:
            raise ValueError("模型尚未訓練")
        
        X = np.array([[mock_score]])
        X_scaled = self.scaler.transform(X)
        predicted = self.model.predict(X_scaled)[0]
        
        return max(0, min(60, predicted))  # 限制在合理範圍


def create_training_data_from_predictions():
    """
    從歷史預測記錄建立訓練資料
    這需要實際的錄取結果才能建立有效的訓練資料
    """
    # 查詢所有有實際結果的預測記錄
    # 實際實作時需要根據真實資料調整
    pass
