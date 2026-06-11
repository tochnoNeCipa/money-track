#!/bin/bash
# ============================================================
# Скрипт автотестирования всех 12 тест-кейсов (HTTPie)
# Запуск: bash run_tests.sh
# ============================================================

BASE="http://127.0.0.1:8000/api"
PASS=0
FAIL=0

check() {
    local num="$1" name="$2" expected="$3" actual="$4"
    if [ "$actual" = "$expected" ]; then
        echo "✅  Тест $num: $name — HTTP $actual"
        PASS=$((PASS+1))
    else
        echo "❌  Тест $num: $name — ожидали $expected, получили $actual"
        FAIL=$((FAIL+1))
    fi
}

echo "======================================================"
echo "  MoneyTrack API — Тестирование всех 12 тест-кейсов  "
echo "======================================================"

# ─── Тест 1: Регистрация (валидные данные) ───────────────────
RESP=$(http --ignore-stdin -b POST $BASE/auth/register/ \
    username='alice' email='alice@example.com' \
    password='securePass123' password2='securePass123' 2>/dev/null)
STATUS=$(http --ignore-stdin -h POST $BASE/auth/register/ \
    username='alice2' email='alice2@example.com' \
    password='securePass123' password2='securePass123' 2>/dev/null | head -1 | awk '{print $2}')
check 1 "Регистрация (валидные данные)" "201" "$STATUS"
TOKEN_ALICE=$(echo "$RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])" 2>/dev/null)

# Если токен не получили — регистрируем заново
if [ -z "$TOKEN_ALICE" ]; then
    RESP2=$(http --ignore-stdin -b POST $BASE/auth/register/ \
        username='alice3' email='alice3@example.com' \
        password='securePass123' password2='securePass123' 2>/dev/null)
    TOKEN_ALICE=$(echo "$RESP2" | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])" 2>/dev/null)
fi

# ─── Тест 2: Регистрация (пароли не совпадают) ───────────────
STATUS=$(http --ignore-stdin -h POST $BASE/auth/register/ \
    username='baduser' password='pass1111' password2='pass2222' 2>/dev/null | head -1 | awk '{print $2}')
check 2 "Регистрация (пароли не совпадают)" "400" "$STATUS"

# ─── Тест 3: Получение токена (верный пароль) ────────────────
STATUS=$(http --ignore-stdin -h POST http://127.0.0.1:8000/api/auth/token/ \
    username='admin' password='admin123' 2>/dev/null | head -1 | awk '{print $2}')
check 3 "Получение токена (верный пароль)" "200" "$STATUS"

# Берём токен у alice через token endpoint
TOKEN_ALICE=$(http --ignore-stdin -b POST http://127.0.0.1:8000/api/auth/token/ \
    username='alice2' password='securePass123' 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('token',''))" 2>/dev/null)

# ─── Тест 4: GET список без токена ───────────────────────────
STATUS=$(http --ignore-stdin -h GET $BASE/transactions/ 2>/dev/null | head -1 | awk '{print $2}')
check 4 "GET список без токена" "401" "$STATUS"

# ─── Тест 5: Создать объект (POST) ───────────────────────────
STATUS=$(http --ignore-stdin -h POST $BASE/transactions/ \
    "Authorization: Token $TOKEN_ALICE" \
    amount='2500.00' category='Еда' description='Продукты' is_income:=false 2>/dev/null | head -1 | awk '{print $2}')
check 5 "Создать объект (POST)" "201" "$STATUS"

# Создаём ещё 2 объекта для дальнейших тестов
http --ignore-stdin -b POST $BASE/transactions/ \
    "Authorization: Token $TOKEN_ALICE" \
    amount='50000.00' category='Зарплата' description='Октябрь' is_income:=true > /dev/null 2>&1
OBJ_ID=$(http --ignore-stdin -b POST $BASE/transactions/ \
    "Authorization: Token $TOKEN_ALICE" \
    amount='1200.00' category='Транспорт' description='Такси' is_income:=false 2>/dev/null \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('id','1'))" 2>/dev/null)
OBJ_ID=${OBJ_ID:-1}

# ─── Тест 6: Получить список (GET) ───────────────────────────
STATUS=$(http --ignore-stdin -h GET $BASE/transactions/ \
    "Authorization: Token $TOKEN_ALICE" 2>/dev/null | head -1 | awk '{print $2}')
check 6 "Получить список (GET)" "200" "$STATUS"

# ─── Тест 7: Частичное обновление (PATCH) ────────────────────
STATUS=$(http --ignore-stdin -h PATCH $BASE/transactions/$OBJ_ID/ \
    "Authorization: Token $TOKEN_ALICE" \
    description='Обновлённое такси' 2>/dev/null | head -1 | awk '{print $2}')
check 7 "Частичное обновление (PATCH)" "200" "$STATUS"

# ─── Тест 8: Удаление своего объекта (DELETE) ────────────────
DEL_ID=$(http --ignore-stdin -b POST $BASE/transactions/ \
    "Authorization: Token $TOKEN_ALICE" \
    amount='100.00' category='Удалить' is_income:=false 2>/dev/null \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('id',''))" 2>/dev/null)
STATUS=$(http --ignore-stdin -h DELETE $BASE/transactions/$DEL_ID/ \
    "Authorization: Token $TOKEN_ALICE" 2>/dev/null | head -1 | awk '{print $2}')
check 8 "Удаление своего объекта (DELETE)" "204" "$STATUS"

# ─── Тест 9: Доступ к чужому объекту (изоляция) ──────────────
# Регистрируем боба
TOKEN_BOB=$(http --ignore-stdin -b POST $BASE/auth/register/ \
    username='bob' password='bobPass456' password2='bobPass456' 2>/dev/null \
    | python3 -c "import sys,json; print(json.load(sys.stdin).get('token',''))" 2>/dev/null)
STATUS=$(http --ignore-stdin -h GET $BASE/transactions/$OBJ_ID/ \
    "Authorization: Token $TOKEN_BOB" 2>/dev/null | head -1 | awk '{print $2}')
check 9 "Доступ к чужому объекту (изоляция)" "404" "$STATUS"

# ─── Тест 10: Статистика / баланс (кастомный action) ─────────
STATUS=$(http --ignore-stdin -h GET $BASE/transactions/balance/ \
    "Authorization: Token $TOKEN_ALICE" 2>/dev/null | head -1 | awk '{print $2}')
check 10 "Кастомный action /balance/" "200" "$STATUS"

# ─── Тест 11: Фильтрация по категории ────────────────────────
STATUS=$(http --ignore-stdin -h GET "$BASE/transactions/?category=Еда" \
    "Authorization: Token $TOKEN_ALICE" 2>/dev/null | head -1 | awk '{print $2}')
check 11 "Фильтрация по категории (?category=Еда)" "200" "$STATUS"

# ─── Тест 12: POST с невалидными данными (amount=0) ──────────
STATUS=$(http --ignore-stdin -h POST $BASE/transactions/ \
    "Authorization: Token $TOKEN_ALICE" \
    amount='0' category='Тест' is_income:=false 2>/dev/null | head -1 | awk '{print $2}')
check 12 "POST с невалидными данными (amount=0)" "400" "$STATUS"

echo "======================================================"
echo "  Результат: ✅ $PASS пройдено  ❌ $FAIL провалено"
echo "======================================================"
