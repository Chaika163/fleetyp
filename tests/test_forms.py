import unittest
from app import create_app, db
from app.forms.user import UserForm
from app.forms.vehicle import VehicleForm


class TestPasswordValidation(unittest.TestCase):
    
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_password_too_short(self):
        with self.app.test_request_context():
            form = UserForm(data={
                'username': 'testuser',
                'email': 'test@test.ru',
                'first_name': 'Тест',
                'last_name': 'Тестов',
                'role': 'operator',
                'password': 'Short1!',
                'password2': 'Short1!'
            })
            self.assertFalse(form.validate())
    
    def test_password_no_uppercase(self):
        with self.app.test_request_context():
            form = UserForm(data={
                'username': 'testuser',
                'email': 'test@test.ru',
                'first_name': 'Тест',
                'last_name': 'Тестов',
                'role': 'operator',
                'password': 'password123!',
                'password2': 'password123!'
            })
            self.assertFalse(form.validate())
    
    def test_password_no_special_char(self):
        with self.app.test_request_context():
            form = UserForm(data={
                'username': 'testuser',
                'email': 'test@test.ru',
                'first_name': 'Тест',
                'last_name': 'Тестов',
                'role': 'operator',
                'password': 'Password123',
                'password2': 'Password123'
            })
            self.assertFalse(form.validate())


class TestRegistrationNumberValidation(unittest.TestCase):
    
    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
    
    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_valid_registration_number(self):
        import re
        pattern = r'^[АВЕКМНОРСТУХABEKMHOPCTYX][0-9]{3}[АВЕКМНОРСТУХABEKMHOPCTYX]{2} [0-9]{2,3}$'
        
        valid_numbers = ['А123АА 77', 'В456ВВ 177', 'Е789ЕЕ 99']
        for num in valid_numbers:
            self.assertIsNotNone(re.match(pattern, num), f'{num} должен быть валидным')
    
    def test_invalid_registration_number(self):
        import re
        pattern = r'^[АВЕКМНОРСТУХABEKMHOPCTYX][0-9]{3}[АВЕКМНОРСТУХABEKMHOPCTYX]{2} [0-9]{2,3}$'
        
        invalid_numbers = ['123456', 'Б123АА 77', 'А123АА77', 'А12АА 77']
        for num in invalid_numbers:
            self.assertIsNone(re.match(pattern, num), f'{num} должен быть невалидным')


if __name__ == '__main__':
    unittest.main()
