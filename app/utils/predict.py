from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import load_img, img_to_array
import numpy as np

MODEL_PATH = 'models/OASIS_Model.h5'
model = load_model(MODEL_PATH)

def predict_image(image_path):
    img = load_img(image_path, target_size=(150, 150))  # ✅ taille d'entrée du modèle
    img_array = img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = img_array / 255.0

    prediction = model.predict(img_array)[0]  # shape (4,) car softmax 4 classes
    class_index = np.argmax(prediction)
    score = prediction[class_index]
    return float(score), int(class_index)
