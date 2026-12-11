#!/usr/bin/env bash
# exit on error
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate

if [ "${CLEAN_CURRICULUM}" = "1" ]; then
  python manage.py clean_kicd_curriculum \
    --area="Mathematics" \
    --grade="Grade 7" \
    --clear-schemes \
    --reseed
fi

python manage.py createsuperuser --noinput || true