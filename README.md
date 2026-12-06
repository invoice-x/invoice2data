# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/invoice-x/invoice2data/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                                                  |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|------------------------------------------------------ | -------: | -------: | -------: | -------: | ------: | --------: |
| src/invoice2data/\_\_init\_\_.py                      |        8 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/\_\_main\_\_.py                      |      238 |       16 |       86 |       15 |     90% |108-\>113, 113-\>118, 148, 157, 207, 241-243, 258, 266-\>exit, 422, 424, 427, 459-460, 528-529, 540, 584-\>587, 588-589 |
| src/invoice2data/ai/\_\_init\_\_.py                   |        6 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/ai/\_\_interface\_\_.py              |       18 |        2 |        2 |        0 |     90% |    33, 52 |
| src/invoice2data/ai/config.py                         |       11 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/ai/fallback.py                       |       42 |        3 |       16 |        2 |     91% | 83, 86-87 |
| src/invoice2data/ai/providers/\_\_init\_\_.py         |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/ai/providers/mock.py                 |        9 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/ai/providers/openai\_compatible.py   |       28 |        1 |        4 |        2 |     91% |75, 93-\>95 |
| src/invoice2data/ai/schema\_json.py                   |       13 |        0 |        2 |        0 |    100% |           |
| src/invoice2data/ai/template\_generator.py            |       42 |        3 |       16 |        3 |     90% |76, 83, 134 |
| src/invoice2data/api.py                               |      177 |       15 |       74 |       10 |     88% |159-\>164, 192, 282-283, 302-\>301, 304, 464-\>466, 489-497, 514-\>512, 516, 532-\>exit, 541 |
| src/invoice2data/exceptions.py                        |       23 |        0 |        4 |        1 |     96% |   41-\>43 |
| src/invoice2data/extract/\_\_init\_\_.py              |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/\_dates.py                   |       42 |        2 |       10 |        0 |     96% |     34-35 |
| src/invoice2data/extract/\_regex.py                   |       64 |        0 |       14 |        0 |    100% |           |
| src/invoice2data/extract/candidates.py                |       59 |        4 |       20 |        3 |     91% |90-91, 125-\>123, 159, 161 |
| src/invoice2data/extract/excalibur.py                 |       35 |        0 |       10 |        0 |    100% |           |
| src/invoice2data/extract/invoice\_template.py         |      267 |       18 |      134 |       17 |     91% |117, 149, 154, 223, 229, 281, 295, 332-\>316, 432, 441-442, 488-\>exit, 491-\>exit, 560-\>555, 567-\>566, 587, 596-597, 614-620, 647-648 |
| src/invoice2data/extract/labels.py                    |       33 |        0 |        6 |        0 |    100% |           |
| src/invoice2data/extract/loader.py                    |      120 |        8 |       52 |        7 |     91% |76-80, 82-\>74, 118, 183-\>170, 226-230, 239-243, 249 |
| src/invoice2data/extract/parsers/\_\_init\_\_.py      |        3 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/parsers/\_\_interface\_\_.py |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/parsers/lines.py             |      159 |        3 |       92 |        9 |     95% |78, 121-\>138, 150-\>152, 165-\>167, 225-\>224, 256, 261, 420-\>417, 443-\>451 |
| src/invoice2data/extract/parsers/records.py           |       13 |        0 |        8 |        0 |    100% |           |
| src/invoice2data/extract/parsers/regex.py             |       81 |        6 |       42 |        4 |     92% |46-47, 53, 100-103, 122 |
| src/invoice2data/extract/parsers/static.py            |        9 |        0 |        2 |        0 |    100% |           |
| src/invoice2data/extract/plugins/\_\_init\_\_.py      |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/plugins/\_\_interface\_\_.py |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/extract/plugins/camelot.py           |       50 |        0 |       16 |        0 |    100% |           |
| src/invoice2data/extract/plugins/lines.py             |        9 |        0 |        2 |        1 |     91% | 46-\>exit |
| src/invoice2data/extract/plugins/tables.py            |       90 |       10 |       52 |        9 |     87% |47, 57, 67-\>60, 95, 121-122, 155, 161, 205-206, 217 |
| src/invoice2data/extract/schema.py                    |       39 |        1 |       24 |        3 |     94% |136, 185-\>184, 188-\>187 |
| src/invoice2data/extract/suggestions.py               |       19 |        0 |       10 |        0 |    100% |           |
| src/invoice2data/extract/template\_builder.py         |       59 |        3 |       20 |        4 |     91% |59, 139, 174-\>172, 176 |
| src/invoice2data/extract/unece\_uom.py                |       24 |        0 |       16 |        0 |    100% |           |
| src/invoice2data/extract/utils.py                     |       23 |        2 |       16 |        2 |     90% |15-\>32, 30-31 |
| src/invoice2data/extract/validators.py                |       24 |        0 |        6 |        0 |    100% |           |
| src/invoice2data/input/\_\_init\_\_.py                |       77 |        2 |       22 |        2 |     96% |  103, 128 |
| src/invoice2data/input/\_\_interface\_\_.py           |        0 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/input/doctr.py                       |       32 |        0 |        6 |        0 |    100% |           |
| src/invoice2data/input/gvision.py                     |       55 |        7 |       12 |        4 |     84% |28-29, 62-66, 70, 73, 124 |
| src/invoice2data/input/hotpdf.py                      |       12 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/input/ocrmypdf.py                    |       54 |        7 |       14 |        5 |     79% |74-\>77, 81-87, 117-\>119, 121-\>132, 145-146 |
| src/invoice2data/input/paddleocr.py                   |       38 |        6 |        6 |        0 |     86% | 32, 66-72 |
| src/invoice2data/input/pdfium.py                      |       41 |        0 |        8 |        0 |    100% |           |
| src/invoice2data/input/pdfminer\_wrapper.py           |       30 |        0 |        2 |        0 |    100% |           |
| src/invoice2data/input/pdfoxide.py                    |       12 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/input/pdfplumber.py                  |       18 |        3 |        2 |        0 |     85% |     36-38 |
| src/invoice2data/input/pdftotext.py                   |       73 |        4 |       24 |        3 |     93% |57-58, 140-\>143, 173, 193 |
| src/invoice2data/input/tesseract.py                   |       93 |        0 |       24 |        0 |    100% |           |
| src/invoice2data/input/text.py                        |        4 |        0 |        0 |        0 |    100% |           |
| src/invoice2data/output/\_\_init\_\_.py               |       17 |        0 |        4 |        0 |    100% |           |
| src/invoice2data/output/to\_csv.py                    |       46 |        2 |       22 |        2 |     94% |    61, 86 |
| src/invoice2data/output/to\_json.py                   |       18 |        0 |       10 |        0 |    100% |           |
| src/invoice2data/output/to\_xml.py                    |       39 |        1 |       18 |        2 |     95% |30, 77-\>exit |
| tests/\_\_init\_\_.py                                 |        0 |        0 |        0 |        0 |    100% |           |
| tests/common.py                                       |       17 |        0 |        8 |        0 |    100% |           |
| tests/test\_ai.py                                     |       56 |        0 |        4 |        0 |    100% |           |
| tests/test\_ai\_fallback.py                           |       34 |        1 |        0 |        0 |     97% |        41 |
| tests/test\_area\_extraction.py                       |       44 |        0 |        0 |        0 |    100% |           |
| tests/test\_camelot.py                                |       83 |        6 |        2 |        1 |     92% |   180-188 |
| tests/test\_candidates.py                             |       48 |        0 |        2 |        0 |    100% |           |
| tests/test\_cli.py                                    |      254 |       33 |       66 |        6 |     85% |23, 60-\>59, 154, 183, 210, 383, 393-416, 424-455, 493 |
| tests/test\_cli\_logging.py                           |       33 |        0 |        0 |        0 |    100% |           |
| tests/test\_cross\_page\_lines.py                     |       37 |        0 |        0 |        0 |    100% |           |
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
| tests/test\_invoice\_template.py                      |      117 |        2 |        2 |        1 |     97% |   48, 265 |
| tests/test\_issue\_497.py                             |       17 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_535.py                             |       49 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_544.py                             |       18 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_608.py                             |       34 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_618.py                             |       11 |        0 |        0 |        0 |    100% |           |
| tests/test\_issue\_652.py                             |       79 |        1 |        2 |        0 |     99% |       161 |
| tests/test\_labels.py                                 |       51 |        0 |        4 |        0 |    100% |           |
| tests/test\_lib.py                                    |      226 |       18 |       36 |        6 |     91% |36-37, 51, 73-75, 112-114, 146, 284, 299, 333-341, 385 |
| tests/test\_lines\_alternatives.py                    |       42 |        0 |        0 |        0 |    100% |           |
| tests/test\_lines\_replace.py                         |       20 |        1 |        0 |        0 |     95% |        12 |
| tests/test\_loader.py                                 |      145 |        0 |        0 |        0 |    100% |           |
| tests/test\_loader\_errors.py                         |       19 |        0 |        0 |        0 |    100% |           |
| tests/test\_main.py                                   |        9 |        0 |        0 |        0 |    100% |           |
| tests/test\_main\_helpers.py                          |       47 |        0 |        0 |        0 |    100% |           |
| tests/test\_ocrmypdf.py                               |       30 |        0 |        0 |        0 |    100% |           |
| tests/test\_output\_stdout.py                         |       20 |        0 |        0 |        0 |    100% |           |
| tests/test\_output\_xml.py                            |       25 |        0 |        0 |        0 |    100% |           |
| tests/test\_paddleocr.py                              |       32 |        0 |        0 |        0 |    100% |           |
| tests/test\_page\_ranges.py                           |       84 |        0 |        0 |        0 |    100% |           |
| tests/test\_pdf\_backends.py                          |       39 |        0 |        0 |        0 |    100% |           |
| tests/test\_property.py                               |       69 |        2 |        0 |        0 |     97% |   117-118 |
| tests/test\_record\_values.py                         |       24 |        1 |        0 |        0 |     96% |        11 |
| tests/test\_regex\_cache.py                           |       16 |        0 |        0 |        0 |    100% |           |
| tests/test\_regex\_engine.py                          |       16 |        0 |        0 |        0 |    100% |           |
| tests/test\_regex\_timeout.py                         |       98 |        0 |        2 |        0 |    100% |           |
| tests/test\_schema.py                                 |       18 |        0 |        0 |        0 |    100% |           |
| tests/test\_static.py                                 |       11 |        0 |        0 |        0 |    100% |           |
| tests/test\_suggestions.py                            |       15 |        0 |        0 |        0 |    100% |           |
| tests/test\_tables\_group\_single\_row.py             |       27 |        0 |        0 |        0 |    100% |           |
| tests/test\_tax\_lines.py                             |       13 |        0 |        0 |        0 |    100% |           |
| tests/test\_template\_builder.py                      |       51 |        0 |        0 |        0 |    100% |           |
| tests/test\_template\_generator.py                    |       42 |        1 |        0 |        0 |     98% |        63 |
| tests/test\_template\_rot.py                          |       63 |        3 |       24 |        2 |     94% |80-\>exit, 97, 121-122 |
| tests/test\_tesseract.py                              |      106 |        0 |        0 |        0 |    100% |           |
| tests/test\_text\_cache.py                            |       39 |        0 |        0 |        0 |    100% |           |
| tests/test\_unece\_uom.py                             |       45 |        0 |        0 |        0 |    100% |           |
| tests/test\_validators.py                             |       28 |        0 |        0 |        0 |    100% |           |
| **TOTAL**                                             | **5308** |  **203** | **1106** |  **130** | **94%** |           |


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