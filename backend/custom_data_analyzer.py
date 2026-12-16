import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
import warnings
warnings.filterwarnings('ignore')

class MessDataAnalyzer:
    def __init__(self, dataset_path):
        self.dataset_path = dataset_path
        self.df = None
        self.popularity_data = None
        self.waste_patterns = None
        
    def load_and_clean_data(self):
        """Load and clean the dataset"""
        try:
            self.df = pd.read_csv(self.dataset_path)
            self.df['Date'] = pd.to_datetime(self.df['Date'])
            
            # Calculate additional metrics
            self.df['Consumption_Rate'] = (self.df['Likes'] / self.df['Total Students arrived on the Mess']).fillna(0)
            self.df['Waste_Percentage'] = (self.df['Cooked Food Waste'] / self.df['Cooked Food Quantity'] * 100).fillna(0)
            self.df['Attendance_Rate'] = (self.df['Total Students arrived on the Mess'] / self.df['Total Students arrived on college'] * 100).fillna(0)
            
            print(f"✅ Dataset loaded successfully!")
            print(f"📅 Date range: {self.df['Date'].min().strftime('%Y-%m-%d')} to {self.df['Date'].max().strftime('%Y-%m-%d')}")
            print(f"📊 Total records: {len(self.df)}")
            print(f"🍽️  Unique menu items: {self.df['Menu Items'].nunique()}")
            
            return True
        except Exception as e:
            print(f"❌ Error loading dataset: {e}")
            return False
    
    def analyze_food_popularity(self):
        """Analyze food item popularity and waste patterns"""
        food_stats = self.df.groupby('Menu Items').agg({
            'Average Rating': 'mean',
            'Likes': 'sum',
            'Dislikes': 'sum',
            'Cooked Food Waste': 'mean',
            'Waste_Percentage': 'mean',
            'Consumption_Rate': 'mean'
        }).round(3)
        
        food_stats['Total_Feedback'] = food_stats['Likes'] + food_stats['Dislikes']
        food_stats['Like_Ratio'] = (food_stats['Likes'] / food_stats['Total_Feedback']).round(3)
        food_stats['Popularity_Score'] = (
            food_stats['Average Rating'] * 0.4 + 
            food_stats['Like_Ratio'] * 0.4 + 
            food_stats['Consumption_Rate'] * 0.2
        ).round(3)
        
        self.popularity_data = food_stats.sort_values('Popularity_Score', ascending=False)
        
        print("\n🏆 TOP 5 MOST POPULAR FOODS:")
        for i, (food, score) in enumerate(self.popularity_data.head(5)['Popularity_Score'].items()):
            print(f"  {i+1}. {food} (Score: {score})")
        
        return self.popularity_data
    
    def analyze_waste_patterns(self):
        """Analyze waste patterns by meal type, day, and food"""
        waste_by_meal = self.df.groupby('Meal Type').agg({
            'Cooked Food Waste': 'mean',
            'Waste_Percentage': 'mean'
        }).round(2)
        
        waste_by_day = self.df.groupby('Days of the Week').agg({
            'Cooked Food Waste': 'mean', 
            'Waste_Percentage': 'mean'
        }).round(2)
        
        waste_reasons = self.df['Reason for Food Waste'].value_counts()
        
        self.waste_patterns = {
            'by_meal': waste_by_meal,
            'by_day': waste_by_day,
            'reasons': waste_reasons
        }
        
        print("\n🗑️  WASTE ANALYSIS:")
        print(f"  Highest waste meal: {waste_by_meal['Waste_Percentage'].idxmax()} ({waste_by_meal['Waste_Percentage'].max()}%)")
        print(f"  Lowest waste meal: {waste_by_meal['Waste_Percentage'].idxmin()} ({waste_by_meal['Waste_Percentage'].min()}%)")
        print(f"  Most common waste reason: {waste_reasons.index[0]}")
        
        return self.waste_patterns
    
    def generate_recommendations(self):
        """Generate food waste reduction recommendations"""
        recommendations = []
        
        # High waste foods to avoid
        high_waste_foods = self.popularity_data[self.popularity_data['Waste_Percentage'] > 15]
        if not high_waste_foods.empty:
            recommendations.append({
                'type': 'warning',
                'message': f"🚫 AVOID: {', '.join(high_waste_foods.head(3).index)} (High waste >15%)",
                'impact': 'High'
            })
        
        # Best performing foods
        best_foods = self.popularity_data[
            (self.popularity_data['Waste_Percentage'] < 5) & 
            (self.popularity_data['Popularity_Score'] > 0.7)
        ]
        if not best_foods.empty:
            recommendations.append({
                'type': 'success', 
                'message': f"✅ RECOMMEND: {', '.join(best_foods.head(3).index)} (Low waste, high popularity)",
                'impact': 'High'
            })
        
        # Meal type optimization
        best_meal = self.waste_patterns['by_meal']['Waste_Percentage'].idxmin()
        recommendations.append({
            'type': 'info',
            'message': f"📊 Best performing meal type: {best_meal}",
            'impact': 'Medium'
        })
        
        return recommendations
    
    def predict_consumption(self, menu_item, meal_type, day_of_week):
        """Predict consumption for a menu item"""
        try:
            item_data = self.df[
                (self.df['Menu Items'] == menu_item) & 
                (self.df['Meal Type'] == meal_type) &
                (self.df['Days of the Week'] == day_of_week)
            ]
            
            if len(item_data) > 0:
                avg_consumption = item_data['Total Students arrived on the Mess'].mean()
                avg_waste = item_data['Cooked Food Waste'].mean()
                avg_rating = item_data['Average Rating'].mean()
                
                return {
                    'predicted_consumption': round(avg_consumption),
                    'predicted_waste': round(avg_waste, 2),
                    'historical_rating': round(avg_rating, 2),
                    'confidence': 'High' if len(item_data) > 3 else 'Medium'
                }
            else:
                return {
                    'predicted_consumption': 120,  # Default fallback
                    'predicted_waste': 5.0,
                    'historical_rating': 4.0,
                    'confidence': 'Low'
                }
        except:
            return {
                'predicted_consumption': 120,
                'predicted_waste': 5.0, 
                'historical_rating': 4.0,
                'confidence': 'Low'
            }

# Example usage
if __name__ == "__main__":
    # Initialize analyzer
    analyzer = MessDataAnalyzer('../data/original_dataset.csv')
    
    # Load and analyze data
    if analyzer.load_and_clean_data():
        popularity = analyzer.analyze_food_popularity()
        waste_patterns = analyzer.analyze_waste_patterns()
        recommendations = analyzer.generate_recommendations()
        
        print("\n" + "="*60)
        print("🎯 FOOD WASTE REDUCTION RECOMMENDATIONS")
        print("="*60)
        for rec in recommendations:
            print(f"• {rec['message']}")
        
        # Sample prediction
        print("\n🔮 SAMPLE PREDICTION:")
        prediction = analyzer.predict_consumption(
            "Dosai with Coconut Chutney and Sambar", 
            "Dinner", 
            "Mon"
        )
        print(f"  Menu: Dosai with Coconut Chutney and Sambar")
        print(f"  Predicted Consumption: {prediction['predicted_consumption']} students")
        print(f"  Predicted Waste: {prediction['predicted_waste']} kg")
        print(f"  Historical Rating: {prediction['historical_rating']}/5")
        print(f"  Confidence: {prediction['confidence']}")