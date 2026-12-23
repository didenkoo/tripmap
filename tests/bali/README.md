# FIX-023A и Б

Из корня репозитория с Node.js 22 и Python 3, при свободном порте 8765:

    npm install --no-save --package-lock=false --ignore-scripts @playwright/test@1.56.1
    npx playwright install --with-deps chromium
    npx playwright test --config playwright.bali.config.cjs

4 проверки запуска, 12 переходов с возвратом, 1 проверка смены ширины. При сбое см. test-results/.

`guide-location.spec.cjs` проверяет кнопку «Я здесь» на всех шести картах: метку с точностью, ошибку отказа в доступе, ожидание ответа и узкие экраны 400/360/320px.
