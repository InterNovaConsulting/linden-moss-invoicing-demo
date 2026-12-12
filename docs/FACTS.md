# Facts checked against Google's own pages

Demo build with made-up data. Checked on 2026-12-12 (pages read through a fetch tool, which can return stored copies).

| What the build relies on | Short quote | URL |
|---|---|---|
| LockService stops code running twice at once | "prevent concurrent access to sections of code" | https://developers.google.com/apps-script/reference/lock/lock-service |
| waitLock gives up with an error after the time given | "timing out with an exception after the provided number of milliseconds" | https://developers.google.com/apps-script/reference/lock/lock |
| releaseLock lets others carry on | "allowing other processes waiting on the lock to continue" | https://developers.google.com/apps-script/reference/lock/lock |
| Script Properties store key/value text | "Sets the given key-value pair in the current Properties store." | https://developers.google.com/apps-script/reference/properties/properties |
| GmailApp.createDraft makes a draft, with options | "Creates a draft email message with optional arguments." | https://developers.google.com/apps-script/reference/gmail/gmail-app |
| createDraft `attachments` option | "an array of files to send with the email" (type BlobSource[]) | same page |
| Utilities.formatDate uses Java date patterns | "Java SE SimpleDateFormat class" | https://developers.google.com/apps-script/reference/utilities/utilities |
| Blob.getAs converts type; PDF is the usual option | "'application/pdf' is the only valid option" (for most blobs) | https://developers.google.com/apps-script/reference/base/blob |
| DriveApp.createFile / getFolderById | "Gets the folder with the given ID." | https://developers.google.com/apps-script/reference/drive/drive-app |
| Menus and alerts in a Sheet | "Creates a builder that can be used to add a menu" | https://developers.google.com/apps-script/reference/base/ui |
| Sheet formula FILTER | "Returns only rows or columns that meet the specified conditions." | https://support.google.com/docs/answer/3093197 |
| Sheet formula SUMIFS | "Returns the sum of a range depending on multiple criteria." | https://support.google.com/docs/answer/3238496 |
| Drive turns images into text with OCR | "Drive uses Optical Character Recognition (OCR) to convert the image to text" | https://developers.google.com/drive/api/guides/manage-uploads |
| Drive can convert PDFs and photos to text by hand | "You can convert PDFs (multipage documents) or photo files" | https://support.google.com/drive/answer/176692 |
| That help page limits | "The file should be 2 MB or smaller." and "Text should be at least 10 pixels high." | same page |

## Not verified, so left out or flagged

- **PDF text recognition through the Drive API.** The developer page only says OCR applies to images. The help page says PDFs can be converted by hand. Whether the API does the same for PDFs is not stated, so the README does not promise it.
- **HTML turned into PDF with `getAs('application/pdf')`.** The Blob page says PDF is the valid target for most blobs. It does not say HTML specifically. The code uses it, and the README says to try one invoice first.
- **Apps Script run time and email limits.** Not checked, so no figures are quoted.
- **Sheet formulas were not run.** The tests check the formula text only. Nobody has opened them in a real Sheet yet.
