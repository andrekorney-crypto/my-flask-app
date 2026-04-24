from flask import Flask, render_template, request, jsonify
from neural_model import model
import traceback

app = Flask(__name__)

# Названия входных параметров (на русском)
INPUT_NAMES = [
    "Высшие уровни (Орь)",
    "Высшие уровни (Березовка)",
    "Высшие уровни за декабрь (Орск)",
    "Низшие уровни воды за декабрь (Орск)"
]

# Описания и единицы измерения
INPUT_DESCRIPTIONS = [
    "Максимальные уровни воды на реке Орь, см",
    "Максимальные уровни воды на реке Березовка, см",
    "Максимальные уровни воды в декабре (Орск), см",
    "Минимальные уровни воды в декабре (Орск), см"
]

# Рекомендуемые диапазоны для валидации
INPUT_RANGES = [
    (86.0, 588.0),    # Орь
    (190.0, 936.0),   # Березовка
    (84.0, 243.0),    # Орск высокие
    (74.0, 208.0)     # Орск низкие
]

@app.route('/')
def index():
    """Главная страница с формой ввода"""
    return render_template('index.html', 
                         input_names=INPUT_NAMES,
                         input_descriptions=INPUT_DESCRIPTIONS,
                         input_ranges=INPUT_RANGES)

@app.route('/predict', methods=['POST'])
def predict():
    """API для получения прогноза"""
    try:
        # Получение данных из формы
        inputs = []
        for i in range(4):
            value = request.form.get(f'input_{i}', type=float)
            
            # Проверка на пустое значение
            if value is None or (isinstance(value, float) and np.isnan(value)):
                value = -9999  # Будет заменено на среднее в модели
            
            # Базовая валидация
            if value != -9999:
                min_val, max_val = INPUT_RANGES[i]
                if value < min_val or value > max_val:
                    return render_template('index.html',
                                         error=f"Значение для '{INPUT_NAMES[i]}' выходит за пределы диапазона [{min_val}, {max_val}]",
                                         input_names=INPUT_NAMES,
                                         input_descriptions=INPUT_DESCRIPTIONS,
                                         input_ranges=INPUT_RANGES,
                                         form_data=request.form)
            
            inputs.append(value)
        
        # Выполнение прогноза
        prediction = model.predict(inputs)
        
        # Форматирование результата
        result = {
            'value': round(prediction, 2),
            'unit': 'см',
            'message': get_prediction_message(prediction)
        }
        
        # Возврат результата
        return render_template('index.html',
                             prediction=result,
                             input_names=INPUT_NAMES,
                             input_descriptions=INPUT_DESCRIPTIONS,
                             input_ranges=INPUT_RANGES,
                             form_data=request.form)
    
    except Exception as e:
        print(traceback.format_exc())
        return render_template('index.html',
                             error=f"Ошибка при прогнозировании: {str(e)}",
                             input_names=INPUT_NAMES,
                             input_descriptions=INPUT_DESCRIPTIONS,
                             input_ranges=INPUT_RANGES,
                             form_data=request.form if 'request' in locals() else None)

@app.route('/api/predict', methods=['POST'])
def predict_api():
    """REST API для прогнозирования (JSON)"""
    try:
        data = request.get_json()
        
        if not data or 'inputs' not in data:
            return jsonify({'error': 'Необходимо передать поле "inputs" с массивом из 4 чисел'}), 400
        
        inputs = data['inputs']
        
        if len(inputs) != 4:
            return jsonify({'error': 'Массив inputs должен содержать ровно 4 значения'}), 400
        
        # Валидация
        for i, value in enumerate(inputs):
            min_val, max_val = INPUT_RANGES[i]
            if value < min_val or value > max_val:
                return jsonify({'error': f'Значение {i} выходит за пределы [{min_val}, {max_val}]'}), 400
        
        prediction = model.predict(inputs)
        
        return jsonify({
            'success': True,
            'prediction': round(prediction, 2),
            'unit': 'cm',
            'input_values': inputs,
            'input_names': INPUT_NAMES
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def get_prediction_message(prediction):
    """Генерация комментария к прогнозу"""
    if prediction < 300:
        return "Низкий уровень половодья"
    elif prediction < 500:
        return "Средний уровень половодья"
    elif prediction < 700:
        return "Высокий уровень половодья"
    else:
        return "Очень высокий уровень половодья - возможны подтопления!"

if __name__ == '__main__':
    # Запуск приложения
    app.run(debug=True, host='0.0.0.0', port=5000)