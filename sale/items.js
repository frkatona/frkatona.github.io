// Category, name, asking price, short description, details, photo numbers
const items = [
  [
    "Music",
    "First Act acoustic guitar",
    55,
    "Padded gig bag included",
    "Natural finish with a black padded bag. The guitar and zipper still need checking.",
    [
      3,
      2,
      1
    ]
  ],
  [
    "Home",
    "Round dining table",
    85,
    "Wood-tone top · Hairpin legs",
    "Black metal legs. Dimensions and tabletop material still to be confirmed.",
    [
      38,
      39
    ]
  ],
  [
    "Electronics",
    "ELEGOO resin 3D printer",
    150,
    "Saturn 8K model unconfirmed",
    "Appears to be a Saturn 8K. Run time and working condition are unknown. Price assumes a working printer.",
    [
      20,
      19
    ]
  ],
  [
    "Music",
    "Alesis Nitro drum kit",
    275,
    "Mesh pads · Untested",
    "Electronic kit with four mesh pads, three cymbals, kick tower, pedals and rack pictured. Power supply, wiring and stool still to be confirmed.",
    [
      6
    ]
  ],
  [
    "Electronics",
    "Philips 55″ 4K Smart TV + entertainment center + Roku",
    180,
    "One dead pixel · Pickup Jan 4–7",
    "Pickup in Lemont, January 4–7, 2027. Pay at pickup. TV works apart from one dead pixel. Remote included, no original box. Includes a Samsung TR46X3 stand with removable glass shelves and a Roku Express 3930X (HD streaming, no 4K).",
    [
      51,
      55
    ],
    "",
    true
  ],
  [
    "Music",
    "Casio digital piano",
    225,
    "CDP-130BK · 88 weighted keys",
    "Includes power supply. Stand and sustain pedal unconfirmed. Keys and speakers still need testing.",
    [
      12,
      11
    ]
  ],
  [
    "Outdoors & Fitness",
    "Folding camp chairs",
    10,
    "4 red chairs · Cup holders",
    "Priced individually. The first photo shows all four chairs. Condition may vary.",
    [
      49,
      14,
      13,
      16,
      15
    ],
    "each"
  ],
  [
    "Outdoors & Fitness",
    "ETHOS dumbbells",
    null,
    "One 25 lb and one 30 lb",
    "Two fixed-weight hex dumbbells, 55 lb total. Only the two dumbbells pictured are included.",
    [
      46,
      47
    ]
  ],
  [
    "Music",
    "Peavey guitar amp",
    65,
    "Rage 158 TransTube · Untested",
    "Cabinet shows dust and wear. Controls and speaker still need testing.",
    [
      35,
      34
    ]
  ],
  [
    "Home",
    "Round serving board",
    20,
    "Stone-look finish and wood",
    "Paddle-shaped serving board. Exact materials and diameter unconfirmed.",
    [
      18,
      17
    ]
  ],
  [
    "Electronics",
    "Creality 3D printer",
    105,
    "Ender-3 V2 Neo · FDM",
    "Test print pending. Price assumes a working printer. Filament and modifications still to be confirmed.",
    [
      22,
      23,
      24
    ]
  ],
  [
    "Music",
    "Montana acoustic guitar",
    115,
    "Hard case included",
    "Larger used case appears to fit. Neck, bridge and case latches still need checking.",
    [
      4,
      5
    ]
  ],
  [
    "Music",
    "Behringer MIDI keyboard",
    135,
    "MOTÖR 49 · Untested",
    "USB MIDI controller with nine motorized faders. Power supply and operation unconfirmed. Keyboard only.",
    [
      33,
      32
    ]
  ],
  [
    "Music",
    "U’King stage light",
    40,
    "ZQ02001 · Moving head",
    "ZQ02001 moving-head fixture. Movement, DMX controls and mounting hardware still to be confirmed.",
    [
      36,
      37
    ],
    ""
  ],
  [
    "Music",
    "ZKYZML 50W rotating stage light",
    35,
    "Fully functional · Minor scratches",
    "One 50W rotating moving-head wash light. Fully functional with minor cosmetic scratches. The powered-on photo shows this fixture.",
    [
      50
    ]
  ],
  [
    "Music",
    "PRORECK SP-15 powered speaker",
    165,
    "15-inch PA speaker · Power cable included",
    "One fully working PRORECK SP-15 powered speaker. Bluetooth and DSP controls, mic/line inputs and XLR output. Includes power cable. Local pickup.",
    [
      58,
      59
    ]
  ],
  [
    "Music",
    "Alto TX310 powered speaker",
    100,
    "10-inch PA speaker · Power cable included",
    "One fully working Alto Professional TX310 powered loudspeaker. 350-watt model with XLR input and link output. Includes power cable. Local pickup.",
    [
      60,
      61
    ]
  ],
  [
    "Music",
    "Knox Audio guitar case",
    45,
    "Small acoustic hard case",
    "Empty case with black plush lining and gold-tone latches. Interior measurements pending.",
    [
      30,
      29,
      28,
      27
    ]
  ],
  [
    "Music",
    "Behringer FCB1010",
    45,
    "Missing right pedal",
    "MIDI foot controller with an exposed mounting bracket. Switches and remaining expression pedal untested.",
    [
      48,
      21
    ],
    "",
    true
  ],
  [
    "Music",
    "Mackie ProFX8v2 mixer",
    125,
    "8-channel USB mixer · Testing pending",
    "ProFX8v2 with onboard effects and graphic EQ. Price assumes working condition. Channel, USB and effects checks are pending. Power cable and pictured bag inclusion still to be confirmed.",
    [
      62
    ]
  ],
  [
    "Music",
    "Amazon Basics speaker tripod",
    20,
    "Adjustable stand · Price tentative",
    "One adjustable Amazon Basics speaker tripod. Reference image supplied. Condition, locking knobs and safety pin still to be checked.",
    [
      63
    ]
  ],
  [
    "Electronics",
    "Sony a7S II body",
    550,
    "Body only · $645 with 50mm lens",
    "ILCE-7SM2 with about 10,000 shutter clicks, very few blemishes and one working battery. The Sony FE 50mm f/1.8 lens shown in the body-and-lens photo is included only in the $645 bundle.",
    [
      53,
      54,
      52
    ]
  ],
  [
    "Electronics",
    "Sony a6400 body",
    650,
    "About 20,000 shutter clicks",
    "ILCE-6400. Includes one working battery. Cosmetic condition and charging still to be checked.",
    [
      57
    ]
  ],
  [
    "Electronics",
    "Sony FE 50mm f/1.8 lens",
    125,
    "Lens only · $645 with a7S II",
    "SEL50F18F. The $125 price is for the lens alone. Available with the Sony a7S II body for $645.",
    [
      56,
      52
    ]
  ],
  [
    "Outdoors & Fitness",
    "Greenworks Pro 21″ mower",
    275,
    "80V kit · Price tentative",
    "Push mower with 4.0 Ah battery and charger. Purchased about a year ago. Model GLM801602 and runtime unconfirmed. Photo shows the battery and charger only.",
    [
      26
    ]
  ]
];
