from aiogram.fsm.state import State, StatesGroup

class Workflow(StatesGroup):
    waiting_file = State()
    waiting_password = State()
    waiting_image = State()
    waiting_pdf = State()
