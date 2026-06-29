from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    choosing_date = State()
    choosing_time = State()
    entering_name = State()
    entering_phone = State()
    confirming = State()


class AdminStates(StatesGroup):
    main_menu = State()
    choosing_date = State()
    adding_day = State()
    adding_slots = State()
    viewing_date = State()
    cancelling_booking = State()
