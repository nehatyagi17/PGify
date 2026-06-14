import os
import re
import pickle
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer

# Programmatically ensure NLTK downloads are available
def _init_nltk():
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        nltk.download('stopwords', quiet=True)
        
    try:
        nltk.data.find('corpora/wordnet')
    except LookupError:
        nltk.download('wordnet', quiet=True)
        
    try:
        nltk.data.find('corpora/omw-1.4')
    except LookupError:
        nltk.download('omw-1.4', quiet=True)

_init_nltk()

try:
    stop_words = set(stopwords.words('english'))
except Exception:
    stop_words = set()

lemmatizer = WordNetLemmatizer()
negations = set(['no', 'not', "don't", "didn't", "isn't", "wasn't", "shouldn't", "wouldn't", "couldn't"])

def preprocess(text):
    text = str(text).lower()
    text = re.sub(r'\W', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    tokens = [word for word in text.split() if word not in stop_words or word in negations]
    try:
        tokens = [lemmatizer.lemmatize(word) for word in tokens]
    except Exception:
        pass
    return ' '.join(tokens)

# Load the trained sentiment analysis pipeline (LogisticRegression + TF-IDF)
MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sentiment_model.pkl')
model = None

try:
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, 'rb') as f:
            model = pickle.load(f)
        print("Successfully loaded sentiment model from", MODEL_PATH)
    else:
        print(f"Warning: Sentiment model not found at {MODEL_PATH}")
except Exception as e:
    print(f"Error loading sentiment model: {e}")

def predict_sentiment(text):
    """
    Predicts the sentiment of the given text using the trained model.
    Returns: 'positive', 'neutral', or 'negative'
    """
    if not text or not text.strip():
        return 'neutral'
        
    processed_text = preprocess(text)
    
    # Fallback if model is not loaded
    if model is None:
        # Simple rule-based fallback
        score = 0
        positive_words = ['good', 'great', 'awesome', 'nice', 'clean', 'friendly', 'best', 'love', 'comfortable', 'well']
        negative_words = ['bad', 'dirty', 'poor', 'worst', 'hate', 'rude', 'unfriendly', 'noisy', 'expensive', 'terrible']
        for word in processed_text.split():
            if word in positive_words:
                score += 1
            elif word in negative_words:
                score -= 1
        if score > 0:
            return 'positive'
        elif score < 0:
            return 'negative'
        return 'neutral'

    try:
        prediction = model.predict([processed_text])
        # Prediction might be an array, extract the first element
        pred_label = prediction[0]
        # Standardise the predicted label
        if pred_label in ['positive', 'neutral', 'negative']:
            return pred_label
        return 'neutral'
    except Exception as e:
        print(f"Prediction error: {e}")
        return 'neutral'
