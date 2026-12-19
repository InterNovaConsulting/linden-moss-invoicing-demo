// Made-up data for the Linden and Moss demo. Everything here is invented.
const DEMO_TODAY = '2026-12-14';

const products = [
  ['BX-KRAFT-S-NAT', 'Postal box, kraft, small', 'Boxes', '20 x 15 x 8 cm', 'Natural', 0.62, 20],
  ['BX-KRAFT-M-NAT', 'Postal box, kraft, medium', 'Boxes', '30 x 22 x 10 cm', 'Natural', 0.94, 20],
  ['BX-KRAFT-L-NAT', 'Postal box, kraft, large', 'Boxes', '40 x 30 x 12 cm', 'Natural', 1.38, 20],
  ['BX-GIFT-S-WHT', 'Gift box with lid, small', 'Boxes', '15 x 15 x 6 cm', 'White', 1.10, 20],
  ['BX-GIFT-M-BLK', 'Gift box with lid, medium', 'Boxes', '25 x 18 x 8 cm', 'Black', 1.55, 20],
  ['BG-PAPER-S-NAT', 'Paper bag with handles, small', 'Bags', '18 x 8 x 22 cm', 'Natural', 0.21, 20],
  ['BG-PAPER-M-WHT', 'Paper bag with handles, medium', 'Bags', '26 x 11 x 32 cm', 'White', 0.29, 20],
  ['BG-COTTON-M-NAT', 'Cotton tote bag', 'Bags', '38 x 42 cm', 'Natural', 2.40, 20],
  ['RB-SATIN-10-RED', 'Satin ribbon, 25 m roll', 'Ribbon', '10 mm', 'Red', 2.85, 20],
  ['RB-SATIN-10-IVY', 'Satin ribbon, 25 m roll', 'Ribbon', '10 mm', 'Ivory', 2.85, 20],
  ['RB-JUTE-15-NAT', 'Jute ribbon, 20 m roll', 'Ribbon', '15 mm', 'Natural', 3.10, 20],
  ['TP-TISSUE-50-WHT', 'Tissue paper, 50 sheets', 'Paper', '50 x 75 cm', 'White', 3.90, 20],
  ['TP-TISSUE-50-SAG', 'Tissue paper, 50 sheets', 'Paper', '50 x 75 cm', 'Sage', 4.20, 20],
  ['LB-ROUND-30-GLD', 'Round labels, roll of 250', 'Labels', '30 mm', 'Gold', 4.75, 20],
  ['CR-TWINE-100-NAT', 'Cotton twine ball, 100 m', 'Craft', '100 m', 'Natural', 1.20, 5],
  ['CR-GUIDE-A5', 'Gift wrapping guide booklet', 'Craft', 'A5', 'Mixed', 3.50, 0]
].map(r => ({ sku: r[0], name: r[1], category: r[2], size: r[3], colour: r[4], price: r[5], vatRate: r[6] }));

// id, type, name, contact, email, terms, country, drive, address (lines split by |)
const parties = [
  ['C01', 'Customer', 'Aldwick Gifts', 'Mina Harlow', 'mina.harlow@example.com', '30 days', 'United Kingdom', 'Drive > Customers > Aldwick Gifts', '12 Harbour Row|Westmere|WM4 2LP'],
  ['C02', 'Customer', 'Marlow Craft Co', 'Joss Tarn', 'joss.tarn@example.com', '14 days', 'United Kingdom', 'Drive > Customers > Marlow Craft Co', 'Unit 3, Mill Lane Workshops|Brindle Cross|BC7 9RT'],
  ['C03', 'Customer', 'Quayside Studio', 'Ruth Penhale', 'ruth.penhale@example.com', '14 days', 'United Kingdom', 'Drive > Customers > Quayside Studio', '5 Quayside Walk|Stanmouth|SM1 3DE'],
  ['C04', 'Customer', 'Tern Hill Stationers', 'Abel Crane', 'abel.crane@example.com', '30 days', 'United Kingdom', 'Drive > Customers > Tern Hill Stationers', '28 High Street|Tern Hill|TH2 6QA'],
  ['C05', 'Customer', 'Hartley and Finch Papeterie', 'Ilse Brandt', 'ilse.brandt@example.com', '30 days', 'Germany', 'Drive > Customers > Hartley and Finch Papeterie', 'Lindenstrasse 14|20459 Hartburg'],
  ['C06', 'Customer', 'Pacific Parcel Studio', 'Noor Vance', 'noor.vance@example.com', '45 days', 'United States', 'Drive > Customers > Pacific Parcel Studio', '400 Cedar Wharf Road|Port Harlow, CA 90000'],
  ['C07', 'Customer', 'Birchwell Gifts', 'Tamsin Rook', 'tamsin.rook@example.com', '30 days', '', 'Drive > Customers > Birchwell Gifts', '2 Birchwell Court|Ashby Green|AG5 1ZZ'],
  ['S01', 'Supplier', 'Pennine Board Mills', 'Orla Finch', 'accounts@pennine-board.example.com', '30 days', 'United Kingdom', 'Drive > Suppliers > Pennine Board Mills', 'Board Mill Lane|Pennine Vale|PV2 8XE'],
  ['S02', 'Supplier', 'Corrie Ribbon Works', 'Davy Lowe', 'accounts@corrie-ribbon.example.com', '30 days', 'United Kingdom', 'Drive > Suppliers > Corrie Ribbon Works', '4 Rope Walk|Corrie Bridge|CB1 4NN'],
  ['S03', 'Supplier', 'Harbour Print and Label', 'Sunil Ward', 'accounts@harbour-print.example.com', '14 days', 'United Kingdom', 'Drive > Suppliers > Harbour Print and Label', 'Unit 9, Harbour Estate|Hexford|HX6 2FD'],
  ['S04', 'Supplier', 'Delaney Adhesives', 'Greta Moss', 'accounts@delaney-glue.example.com', '30 days', 'Netherlands', 'Drive > Suppliers > Delaney Adhesives', 'Industrieweg 22|3500 Delaney Stad']
].map(r => ({ id: r[0], type: r[1], name: r[2], contact: r[3], email: r[4], terms: r[5], country: r[6], drive: r[7], address: r[8] || '' }));

// Existing invoices: client, days from demo today until due, lines [sku, qty], payments [[amount or 'full', days after the due date it was paid]]
const invoiceSeeds = [
  { client: 'C06', due: -72, lines: [['RB-SATIN-10-RED', 200], ['TP-TISSUE-50-WHT', 60]], pays: [] },
  { client: 'C04', due: -41, lines: [['BX-KRAFT-S-NAT', 400], ['BG-PAPER-S-NAT', 500]], pays: [[500, -3]] },
  { client: 'C02', due: -20, lines: [['BX-KRAFT-M-NAT', 150], ['TP-TISSUE-50-WHT', 20]], pays: [['full', -3]] },
  { client: 'C01', due: -6, lines: [['BX-KRAFT-M-NAT', 200], ['RB-SATIN-10-RED', 40], ['BG-PAPER-S-NAT', 150]], pays: [] },
  { client: 'C03', due: 2, lines: [['BX-GIFT-M-BLK', 120], ['LB-ROUND-30-GLD', 30]], pays: [] },
  { client: 'C05', due: 5, lines: [['BX-KRAFT-L-NAT', 300], ['RB-JUTE-15-NAT', 60], ['CR-GUIDE-A5', 50]], pays: [] },
  { client: 'C06', due: 8, lines: [['BG-COTTON-M-NAT', 250], ['TP-TISSUE-50-SAG', 80]], pays: [] },
  { client: 'C04', due: 10, lines: [['BG-PAPER-M-WHT', 500], ['CR-TWINE-100-NAT', 80]], pays: [] },
  { client: 'C02', due: 12, lines: [['BX-GIFT-S-WHT', 250], ['RB-SATIN-10-IVY', 50]], pays: [] },
  { client: 'C01', due: 19, lines: [['BX-KRAFT-S-NAT', 300], ['TP-TISSUE-50-WHT', 25]], pays: [] }
];
const FIRST_SEED_SEQ = 1;
const QTY_SCALE = 3;

// Supplier invoices the "reader" found. check = the reader was unsure.
const supplierSeeds = [
  { id: 'SI01', supplier: 'Pennine Board Mills', ref: 'PBM-8841', amount: 1184.00, due: -3, check: false, paid: false, note: '' },
  { id: 'SI02', supplier: 'Corrie Ribbon Works', ref: 'CRW-2207', amount: 312.50, due: 1, check: true, paid: false, note: 'Total was blurred on the scan' },
  { id: 'SI03', supplier: 'Harbour Print and Label', ref: 'HPL-5530', amount: 468.00, due: 3, check: false, paid: false, note: '' },
  { id: 'SI04', supplier: 'Pennine Board Mills', ref: 'PBM-8902', amount: 1930.20, due: 6, check: false, paid: false, note: '' },
  { id: 'SI05', supplier: 'Delaney Adhesives', ref: 'DA-3119', amount: 276.90, due: 8, check: true, paid: false, note: 'Due date digits were faint' },
  { id: 'SI06', supplier: 'Corrie Ribbon Works', ref: 'CRW-2231', amount: 540.00, due: 11, check: false, paid: false, note: '' },
  { id: 'SI07', supplier: 'Harbour Print and Label', ref: 'HPL-5588', amount: 395.00, due: 21, check: false, paid: false, note: '' },
  { id: 'SI08', supplier: 'Pennine Board Mills', ref: 'PBM-8790', amount: 860.00, due: -15, check: false, paid: true, note: '' }
];

const OPENING_BALANCE = 600;

// Example price lists for the Demo tools panel (invented). The first has every kind of problem the data checks catch.
const importSamples = {
  errors: [
    'Product code,Name,Category,Size,Colour,Unit price,VAT rate,Image',
    'BX-MAILER-S-WHT,"Mailer box, small",Boxes,18 x 12 x 5 cm,White,0.85,20,BX-MAILER-S-WHT.jpg',
    'BX-MAILER-S-WHT,"Mailer box, small, repeat",Boxes,18 x 12 x 5 cm,White,0.85,20,',
    'BG-KRAFT-L-NAT,"Kraft paper bag, large",Bags,32 x 14 x 42 cm,Natural,0.00,20,',
    'RB-GROSS-25-BLU,"Grosgrain ribbon, 25 m roll",Ribbon,25 mm,Blue,3.40,,',
    'GF-CARD-A6,"Gift cards, pack of 10",Cards,A6,Mixed,2.10,20,',
    'TP-SILK-50-PNK,"Silk paper, 50 sheets <pink>",Paper,50 x 75 cm,Pink,4.60,20,'
  ].join('\n') + '\n',
  clean: [
    'Product code,Name,Category,Size,Colour,Unit price,VAT rate',
    'BX-MAILER-S-WHT,"Mailer box, small",Boxes,18 x 12 x 5 cm,White,0.85,20',
    'BG-KRAFT-L-NAT,"Kraft paper bag, large",Bags,32 x 14 x 42 cm,Natural,0.34,20',
    'RB-GROSS-25-BLU,"Grosgrain ribbon, 25 m roll",Ribbon,25 mm,Blue,3.40,20',
    'BX-KRAFT-M-NAT,"Postal box, kraft, medium",Boxes,30 x 22 x 10 cm,Natural,0.97,20',
    'TP-SILK-50-PNK,"Silk paper, 50 sheets",Paper,50 x 75 cm,Pink,4.60,20'
  ].join('\n') + '\n'
};
// Demo people. All invented, all example.com. One clerk has been removed, to show the lock-out.
const users = [
  { name: 'Hannah Linden', email: 'hannah.linden@example.com', role: 'owner', status: 'Active', lastActive: '2026-12-14' },
  { name: 'Sam Moss', email: 'sam.moss@example.com', role: 'clerk', status: 'Active', lastActive: '2026-12-13' },
  { name: 'R. Patel', email: 'r.patel@example.com', role: 'accountant', status: 'Active', lastActive: '2026-12-02' },
  { name: 'Jo Reeve', email: 'jo.reeve@example.com', role: 'clerk', status: 'Removed', lastActive: '2026-10-21' },
  { name: 'Priya Nair', email: 'priya.nair@example.com', role: 'clerk, accountant', status: 'Active', lastActive: '2026-12-09' }
];
module.exports = { users, DEMO_TODAY, products, parties, invoiceSeeds, FIRST_SEED_SEQ, QTY_SCALE, supplierSeeds, OPENING_BALANCE, importSamples };
