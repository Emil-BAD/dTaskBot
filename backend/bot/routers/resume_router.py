from aiogram.fsm.state import State, StatesGroup
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.orm import Session
from bot.services.s3_services import S3Services
from db.crud import CommonCRUDOperations as crud
from db.models import Resume, User
from bot.services.document_parser import DocumentParser
import logging
from aiogram.exceptions import TelegramBadRequest

logger = logging.getLogger(__name__)

class ResumeStates(StatesGroup):
    waiting_for_resume = State()

r = Router(name='resume_router')

ALLOWED_TYPES = [
    'application/pdf', 
    'text/html',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/rtf'
]

@r.message(Command("me"))
async def handle_me_command(message: types.Message, state: FSMContext):
    """Handle /me command - request resume upload"""
    try:
        await state.set_state(ResumeStates.waiting_for_resume)
        await message.answer(
            "Пожалуйста, приложите ваше резюме из hh.ru или другой платформы "
            "в формате pdf, html, docx или rtf для обогащения вашей карточки фрилансера.\n\n"
            "Или отправьте ссылку на резюме с hh.ru\n\n"
            "Это поможет нам предлагать вам максимально релевантные задачи и компании."
        )
    except TelegramBadRequest as e:
        logger.error(f"Telegram error in handle_me_command: {e}")
        await state.clear()

@r.message(ResumeStates.waiting_for_resume, F.text.regexp(r'https?://hh\.ru/resume/[a-zA-Z0-9]+'))
async def handle_hh_link(message: types.Message, state: FSMContext):
    """Handle HH.ru resume link"""
    # TODO: Implement HH.ru resume parsing
    await message.answer("Ссылка на резюме с HH.ru получена. В данный момент эта функция находится в разработке.")
    await state.clear()

@r.message(ResumeStates.waiting_for_resume, F.document)
async def handle_resume_upload(
    message: types.Message,
    state: FSMContext,
    db_session: Session,
    user: User
):
    """Handle resume file upload"""
    document = message.document
    

    if document.mime_type not in ALLOWED_TYPES:
        if document.mime_type == 'application/msword':
            await message.answer(
                "❌ Формат DOC не поддерживается.\n\n"
                "Вы можете конвертировать его в DOCX "
                '<a href="https://cloudconvert.com/doc-to-docx">здесь</a> '
                "и отправить снова.",
                parse_mode="HTML"
            )
        else:
            await message.answer(
                "❌ Неподдерживаемый формат файла. "
                f"Получен формат: {document.mime_type}\n"
                "Пожалуйста, отправьте резюме в формате PDF, HTML, DOCX или RTF."
            )
        return

    try:
        file = await message.bot.get_file(document.file_id)
        file_content = await message.bot.download_file(file.file_path)
        
        file_bytes = file_content.read()
        
        parsed_text = DocumentParser.parse_document(file_bytes, document.mime_type)
        if not parsed_text:
            logger.error(f"Failed to parse document {document.file_name} of type {document.mime_type}")
            await message.answer(
                "❌ Не удалось извлечь текст из документа. "
                "Пожалуйста, убедитесь что документ содержит текст и попробуйте снова."
            )
            await state.clear()
            return

        
        file_content.seek(0)
        
        s3_client = S3Services()
        file_url = await s3_client.upload_file(
            object_name=f"resume_{document.file_name}",
            file=file_content,
            user_id=user.telegram_id
        )


        crud.deactivate_old_resumes(db_session, user.id)

        resume = crud.create_resume(
            session=db_session,
            user_id=user.id,
            file_url=file_url,
            file_type=document.mime_type,
            raw_text=parsed_text,
            source=None
        )

        await message.answer(
            "✅ Ваше резюме успешно загружено и обработано! "
            "Теперь вы будете получать более релевантные предложения."
        )
        await state.clear()

    except Exception as e:
        logger.error(f"Error processing resume: {e}", exc_info=True) 
        await message.answer(
            "❌ Произошла ошибка при обработке файла. Пожалуйста, попробуйте позже."
        )
        await state.clear()

@r.message(ResumeStates.waiting_for_resume)
async def handle_invalid_resume(message: types.Message):
    await message.answer(
        "Пожалуйста, отправьте файл резюме в формате PDF, HTML, DOC или DOCX, "
        "или ссылку на резюме с hh.ru"
    ) 