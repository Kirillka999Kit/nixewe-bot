# Клиент для Nixewe AI (Groq API)
import requests
from config import API_KEY, API_URL, MODEL_NAME


class NixeweClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.api_url = API_URL
        self.model = MODEL_NAME
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
    
    def chat(self, message: str, system_prompt: str = None) -> str:
        """Отправить сообщение в нейросеть и получить ответ"""
        
        messages = []
        
        # Добавляем системный промпт если есть
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        # Добавляем сообщение пользователя
        messages.append({
            "role": "user",
            "content": message
        })
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 2048
        }
        
        try:
            print(f"🔍 Отправляем запрос в Groq...")
            response = requests.post(
                self.api_url,
                headers=self.headers,
                json=payload,
                timeout=60
            )
            print(f"📊 Статус: {response.status_code}")
            response.raise_for_status()
            data = response.json()
            print(f"✅ Получили ответ")
            
            if "choices" in data and len(data["choices"]) > 0:
                content = data["choices"][0]["message"]["content"]
                print(f"📝 Ответ: {content[:100]}...")
                return content
            else:
                print(f"❌ Нет choices в ответе: {data}")
                return "⚠️ Не удалось получить ответ. Попробуйте ещё раз!"
                
        except requests.exceptions.Timeout:
            return "⏱️ Превышено время ожидания. Повторите запрос."
        except requests.exceptions.RequestException as e:
            return f"⚠️ Ошибка соединения: {str(e)}"
        except Exception as e:
            return f"⚠️ Произошла ошибка: {str(e)}"


# Создаём глобальный экземпляр клиента
nixewe_ai = NixeweClient(API_KEY)
