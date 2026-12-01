# Routes (backend/app.py, Flask)

| URL | Template | Renders |
|---|---|---|
| / | templates/index.html | Hero with search box, popular chips, feature tiles, service grid, categories, trending medicine cards (filled by app.js), FAQ |
| /search?q= | templates/results.html | Search toolbar, filter sidebar (form chips, max price, Rx only), result meta, 'Cheaper options' panel, medicine card grid, pagination |
| /medicine/<id> | templates/medicine_detail.html | Detail page filled by app.js: product image, price + checked date, buy/pharmacy buttons, composition facts, cheaper same-composition options, Jan Aushadhi list price |
| /scanner | templates/scan_medicine.html | Upload dropzone, how-it-works steps, detected medicines list with confirm |
| /disease | templates/disease_guidance.html | Condition search, list of 30 conditions, detail with symptoms/causes/when to get help |
| /assistant | templates/assistant.html | Chat panel with suggested questions |
