from fastapi import APIRouter

from app.api.schemas import LanguageInfo

router = APIRouter(prefix="/api/languages", tags=["languages"])

SUPPORTED_LANGUAGES = [
    LanguageInfo(code="en", name="English"),
    LanguageInfo(code="es", name="Spanish"),
    LanguageInfo(code="fr", name="French"),
    LanguageInfo(code="de", name="German"),
    LanguageInfo(code="it", name="Italian"),
    LanguageInfo(code="pt", name="Portuguese"),
    LanguageInfo(code="nl", name="Dutch"),
    LanguageInfo(code="ru", name="Russian"),
    LanguageInfo(code="zh", name="Chinese (Simplified)"),
    LanguageInfo(code="zh-tw", name="Chinese (Traditional)"),
    LanguageInfo(code="ja", name="Japanese"),
    LanguageInfo(code="ko", name="Korean"),
    LanguageInfo(code="ar", name="Arabic"),
    LanguageInfo(code="hi", name="Hindi"),
    LanguageInfo(code="tr", name="Turkish"),
    LanguageInfo(code="pl", name="Polish"),
    LanguageInfo(code="sv", name="Swedish"),
    LanguageInfo(code="da", name="Danish"),
    LanguageInfo(code="no", name="Norwegian"),
    LanguageInfo(code="fi", name="Finnish"),
    LanguageInfo(code="cs", name="Czech"),
    LanguageInfo(code="el", name="Greek"),
    LanguageInfo(code="he", name="Hebrew"),
    LanguageInfo(code="th", name="Thai"),
    LanguageInfo(code="vi", name="Vietnamese"),
    LanguageInfo(code="id", name="Indonesian"),
    LanguageInfo(code="ms", name="Malay"),
    LanguageInfo(code="ro", name="Romanian"),
    LanguageInfo(code="uk", name="Ukrainian"),
    LanguageInfo(code="hu", name="Hungarian"),
    LanguageInfo(code="bg", name="Bulgarian"),
    LanguageInfo(code="hr", name="Croatian"),
    LanguageInfo(code="sk", name="Slovak"),
    LanguageInfo(code="lt", name="Lithuanian"),
    LanguageInfo(code="lv", name="Latvian"),
    LanguageInfo(code="et", name="Estonian"),
    LanguageInfo(code="sl", name="Slovenian"),
    LanguageInfo(code="ga", name="Irish"),
    LanguageInfo(code="cy", name="Welsh"),
    LanguageInfo(code="sw", name="Swahili"),
    LanguageInfo(code="af", name="Afrikaans"),
    LanguageInfo(code="bn", name="Bengali"),
    LanguageInfo(code="ta", name="Tamil"),
    LanguageInfo(code="te", name="Telugu"),
    LanguageInfo(code="ur", name="Urdu"),
    LanguageInfo(code="fa", name="Persian"),
    LanguageInfo(code="fil", name="Filipino"),
    LanguageInfo(code="ca", name="Catalan"),
    LanguageInfo(code="eu", name="Basque"),
    LanguageInfo(code="gl", name="Galician"),
]


@router.get("", response_model=list[LanguageInfo])
async def list_languages():
    return SUPPORTED_LANGUAGES
