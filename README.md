# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/invoice-x/invoice2data/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                                  |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|------------------------------------------------------ | -------: | -------: | -------: | -------: | ------: | --------: |
| src/invoice2data/\_\_init\_\_.py                      |        8 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/\_\_main\_\_.py                      |      239 |       14 |       88 |       13 |     92% |108-\>113, 113-\>118, 148, 157, 207, 241-243, 258, 266-\>exit, 422, 424, 427, 459-460, 528-529, 540 |
| src/invoice2data/ai/\_\_init\_\_.py                   |        6 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/ai/\_\_interface\_\_.py              |       18 |        2 |        2 |        0 |     90% |    33, 52 |
| src/invoice2data/ai/config.py                         |       11 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/ai/fallback.py                       |       42 |        3 |       16 |        2 |     91% | 83, 86-87 |
| src/invoice2data/ai/providers/\_\_init\_\_.py         |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/ai/providers/mock.py                 |        9 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/ai/providers/openai\_compatible.py   |       28 |        1 |        4 |        2 |     91% |75, 93-\>95 |
| src/invoice2data/ai/schema\_json.py                   |       13 |        0 |        2 |        0 |    100% |           |
| src/invoice2data/ai/template\_generator.py            |       45 |        2 |       16 |        2 |     93% |   84, 137 |
| src/invoice2data/api.py                               |      182 |        4 |       76 |        6 |     96% |159-\>164, 304, 499, 518-\>516, 520, 536-\>exit, 545 |
| src/invoice2data/exceptions.py                        |       23 |        0 |        4 |        1 |     96% |   41-\>43 |
| src/invoice2data/extract/\_\_init\_\_.py              |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/\_dates.py                   |       42 |        2 |       10 |        0 |     96% |     34-35 |
| src/invoice2data/extract/\_regex.py                   |       64 |        0 |       14 |        0 |    100% |           |
| src/invoice2data/extract/candidates.py                |       60 |        4 |       20 |        3 |     91% |95-96, 130-\>128, 164, 166 |
| src/invoice2data/extract/excalibur.py                 |       35 |        0 |       10 |        0 |    100% |           |
| src/invoice2data/extract/invoice\_template.py         |      271 |       15 |      132 |       14 |     93% |118, 150, 155, 224, 230, 296, 333-\>317, 433, 442-443, 489-\>exit, 492-\>exit, 525, 587, 596-597, 650-651 |
| src/invoice2data/extract/labels.py                    |       36 |        0 |        8 |        0 |    100% |           |
| src/invoice2data/extract/loader.py                    |      141 |        8 |       58 |        7 |     92% |129-133, 135-\>127, 171, 236-\>223, 279-283, 292-296, 302 |
| src/invoice2data/extract/parsers/\_\_init\_\_.py      |        3 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/parsers/\_\_interface\_\_.py |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/parsers/lines.py             |      163 |        3 |       94 |        8 |     96% |78, 153-\>155, 168-\>170, 236-\>235, 267, 272, 431-\>428, 454-\>462 |
| src/invoice2data/extract/parsers/records.py           |       17 |        0 |       10 |        0 |    100% |           |
| src/invoice2data/extract/parsers/regex.py             |      105 |        6 |       60 |        4 |     94% |46-47, 53, 100-103, 122 |
| src/invoice2data/extract/parsers/static.py            |        9 |        0 |        2 |        0 |    100% |           |
| src/invoice2data/extract/plugins/\_\_init\_\_.py      |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/plugins/\_\_interface\_\_.py |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/plugins/camelot.py           |       55 |        0 |       18 |        0 |    100% |           |
| src/invoice2data/extract/plugins/lines.py             |        9 |        0 |        2 |        1 |     91% | 46-\>exit |
| src/invoice2data/extract/plugins/tables.py            |       92 |        6 |       56 |        6 |     92% |47, 67-\>60, 95, 121-122, 161, 221 |
| src/invoice2data/extract/schema.py                    |       39 |        1 |       24 |        3 |     94% |136, 185-\>184, 188-\>187 |
| src/invoice2data/extract/suggestions.py               |       19 |        0 |       10 |        0 |    100% |           |
| src/invoice2data/extract/template\_builder.py         |       78 |        3 |       32 |        4 |     94% |105, 185, 220-\>218, 222 |
| src/invoice2data/extract/unece\_uom.py                |       24 |        0 |       16 |        0 |    100% |           |
| src/invoice2data/extract/utils.py                     |       23 |        2 |       16 |        2 |     90% |15-\>32, 30-31 |
| src/invoice2data/extract/validators.py                |       24 |        0 |        6 |        0 |    100% |           |
| src/invoice2data/input/\_\_init\_\_.py                |       77 |        2 |       22 |        2 |     96% |  103, 128 |
| src/invoice2data/input/\_\_interface\_\_.py           |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/input/doctr.py                       |       32 |        0 |        6 |        0 |    100% |           |
| src/invoice2data/input/gvision.py                     |       55 |        7 |       12 |        4 |     84% |28-29, 62-66, 70, 73, 124 |
| src/invoice2data/input/hotpdf.py                      |       12 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/input/ocrmypdf.py                    |       54 |        3 |       14 |        4 |     90% |74-\>77, 87, 121-\>132, 145-146 |
| src/invoice2data/input/paddleocr.py                   |       38 |        6 |        6 |        0 |     86% | 32, 66-72 |
| src/invoice2data/input/pdfium.py                      |       41 |        0 |        8 |        0 |    100% |           |
| src/invoice2data/input/pdfminer\_wrapper.py           |       30 |        0 |        2 |        0 |    100% |           |
| src/invoice2data/input/pdfoxide.py                    |       12 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/input/pdfplumber.py                  |       18 |        3 |        2 |        0 |     85% |     36-38 |
| src/invoice2data/input/pdftotext.py                   |       73 |        4 |       24 |        3 |     93% |57-58, 140-\>143, 173, 193 |
| src/invoice2data/input/tesseract.py                   |       93 |        0 |       24 |        0 |    100% |           |
| src/invoice2data/input/text.py                        |        6 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/output/\_\_init\_\_.py               |       17 |        0 |        4 |        0 |    100% |           |
| src/invoice2data/output/to\_csv.py                    |       46 |        2 |       22 |        2 |     94% |    61, 86 |
| src/invoice2data/output/to\_json.py                   |       18 |        0 |       10 |        0 |    100% |           |
| src/invoice2data/output/to\_xml.py                    |       40 |        1 |       18 |        2 |     95% |30, 77-\>exit |
| tests/\_\_init\_\_.py                                 |        0 |        0 |        0 |        0 |    100% |           |
| tests/common.py                                       |       17 |        0 |        8 |        0 |    100% |           |
| tests/test\_ai.py                                     |       56 |        0 |        4 |        0 |    100% |           |
| tests/test\_ai\_fallback.py                           |       34 |        1 |        0 |        0 |     97% |        41 |
| tests/test\_area\_extraction.py                       |       44 |        0 |        0 |        0 |    100% |           |
| tests/test\_camelot.py                                |      103 |        6 |        2 |        1 |     93% |   239-247 |
| tests/test\_candidates.py                             |       48 |        0 |        2 |        0 |    100% |           |
| tests/test\_cli.py                                    |      280 |        8 |       68 |        9 |     95% |66-\>65, 160, 189, 216, 389, 421, 455, 461, 556 |
| tests/test\_cli\_logging.py                           |       33 |        0 |        0 |        0 |    100% |           |
| tests/test\_cross\_page\_lines.py                     |       47 |        0 |        0 |        0 |    100% |           |
| tests/test\_csv\_output.py                            |       47 |        0 |        0 |        0 |    100% |           |
| tests/test\_dates.py                                  |       29 |        0 |        0 |        0 |    100% |           |
| tests/test\_deprecations.py                           |       11 |        0 |        0 |        0 |    100% |           |
| tests/test\_doctr.py                                  |       46 |        0 |        0 |        0 |    100% |           |
| tests/test\_excalibur.py                              |       55 |        0 |        2 |        0 |    100% |           |
| tests/test\_exceptions.py                             |       36 |        0 |        0 |        0 |    100% |           |
| tests/test\_extraction.py                             |       43 |        5 |       20 |        4 |     83% |30-32, 37, 57-\>49, 73 |
| tests/test\_grouping.py                               |       11 |        0 |        0 |        0 |    100% |           |
| tests/test\_gvision.py                                |       40 |        0 |        0 |        0 |    100% |           |
| tests/test\_iban\_type.py                             |       30 |        0 |        0 |        0 |    100% |           |
| tests/test\_input\_interface.py                       |       22 |        0 |        2 |        0 |    100% |           |
| tests/test\_interactive\_template.py                  |       41 |        0 |        0 |        0 |    100% |           |
| tests/test\_invoice\_template.py                      |      126 |        2 |        2 |        1 |     98% |   64, 281 |
| tests/test\_issue\_497.py                             |       17 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_535.py                             |       67 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_544.py                             |       18 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_608.py                             |       34 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_618.py                             |       11 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_652.py                             |      131 |        1 |        2 |        0 |     99% |       290 |
| tests/test\_labels.py                                 |       58 |        0 |        4 |        0 |    100% |           |
| tests/test\_lib.py                                    |      246 |       18 |       40 |        6 |     92% |36-37, 55, 77-79, 116-118, 150, 354, 369, 403-411, 455 |
| tests/test\_lines\_alternatives.py                    |       42 |        0 |        0 |        0 |    100% |           |
| tests/test\_lines\_replace.py                         |       20 |        1 |        0 |        0 |     95% |        12 |
| tests/test\_loader.py                                 |      145 |        0 |        0 |        0 |    100% |           |
| tests/test\_loader\_errors.py                         |       31 |        0 |        0 |        0 |    100% |           |
| tests/test\_main.py                                   |        9 |        0 |        0 |        0 |    100% |           |
| tests/test\_main\_helpers.py                          |       47 |        0 |        0 |        0 |    100% |           |
| tests/test\_ocrmypdf.py                               |       30 |        0 |        0 |        0 |    100% |           |
| tests/test\_output\_stdout.py                         |       20 |        0 |        0 |        0 |    100% |           |
| tests/test\_output\_xml.py                            |       42 |        0 |        0 |        0 |    100% |           |
| tests/test\_paddleocr.py                              |       32 |        0 |        0 |        0 |    100% |           |
| tests/test\_page\_ranges.py                           |       84 |        0 |        0 |        0 |    100% |           |
| tests/test\_pdf\_backends.py                          |       39 |        0 |        0 |        0 |    100% |           |
| tests/test\_property.py                               |       73 |        2 |        0 |        0 |     97% |   124-125 |
| tests/test\_record\_values.py                         |       59 |        1 |        0 |        0 |     98% |        17 |
| tests/test\_regex\_cache.py                           |       16 |        0 |        0 |        0 |    100% |           |
| tests/test\_regex\_engine.py                          |       16 |        0 |        0 |        0 |    100% |           |
| tests/test\_regex\_timeout.py                         |       98 |        0 |        2 |        0 |    100% |           |
| tests/test\_schema.py                                 |       18 |        0 |        0 |        0 |    100% |           |
| tests/test\_static.py                                 |       11 |        0 |        0 |        0 |    100% |           |
| tests/test\_suggestions.py                            |       15 |        0 |        0 |        0 |    100% |           |
| tests/test\_tables\_group\_single\_row.py             |       27 |        0 |        0 |        0 |    100% |           |
| tests/test\_tables\_optional\_group.py                |       18 |        0 |        0 |        0 |    100% |           |
| tests/test\_tax\_lines.py                             |       42 |        0 |        0 |        0 |    100% |           |
| tests/test\_template\_builder.py                      |      148 |        0 |        2 |        0 |    100% |           |
| tests/test\_template\_generator.py                    |       57 |        1 |        0 |        0 |     98% |        88 |
| tests/test\_template\_rot.py                          |       63 |        3 |       24 |        2 |     94% |80-\>exit, 97, 121-122 |
| tests/test\_tesseract.py                              |      106 |        0 |        0 |        0 |    100% |           |
| tests/test\_tesseract\_e2e.py                         |       19 |        0 |        0 |        0 |    100% |           |
| tests/test\_text.py                                   |       16 |        0 |        0 |        0 |    100% |           |
| tests/test\_text\_cache.py                            |       39 |        0 |        0 |        0 |    100% |           |
| tests/test\_unece\_uom.py                             |       45 |        0 |        0 |        0 |    100% |           |
| tests/test\_validators.py                             |       28 |        0 |        0 |        0 |    100% |           |
| **TOTAL**                                             | **5831** |  **153** | **1164** |  **118** | **96%** |           |


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/invoice-x/invoice2data/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/invoice-x/invoice2data/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/invoice-x/invoice2data/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/invoice-x/invoice2data/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2Finvoice-x%2Finvoice2data%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/invoice-x/invoice2data/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.