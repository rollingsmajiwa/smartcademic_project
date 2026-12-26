"""Full KICD Rationalized Junior Secondary (Grade 9) Kiswahili curriculum seed data."""

GRADE = 9
SUBJECT = "Kiswahili"
CURRICULUM = "KICD Rationalized Junior Secondary (Grade 9)"

APPENDIX_II = {
    "Kusikiliza na Kuzungumza": {
        "assessment_methods": [
            "Kumakinikia jinsi mwanafunzi anavyotumia lugha katika mawasiliano",
            "Kujibu maswali",
            "Maigizo",
            "Kutambua k.m. kwenye orodha",
            "Kuambatanisha maneno na majibu",
            "Mijadala",
            "Mazungumzo",
            "Matumizi ya ishara za mwili k.v. ishara za uso, za mikono na mabega kuimarisha masimulizi yake",
            "Wanafunzi kufanyiana tathmini",
        ],
        "learning_resources": [
            "Chati",
            "Michoro na picha",
            "Mgeni mwalikwa",
            "Vifaa vya kidijitali (k.v. tarakilishi/vipakatalishi, kinasasauti, rununu, projekta, video)",
            "Mti maneno",
            "Kapu maneno",
            "Vitabu mbalimbali",
        ],
        "non_formal_activities": [
            "Kazi ya vikundi",
            "Vyama vya ushirika shuleni",
            "Mijadala inayohusu masuala mtambuko mbalimbali",
            "Ziara za nyanjani",
            "Kutagusana na vyombo vya habari na vifaa vingine vya kidijitali",
        ],
    },
    "Kusoma": {
        "assessment_methods": [
            "Kutunga sentensi k.m. kwa kutumia msamiati lengwa",
            "Kujibu maswali k.m. katika ufahamu",
            "Kutoa muhtasari wa ufahamu au matini yaliyosomwa",
            "Kusoma kwa sauti",
            "Wanafunzi kufanyiana tathmini",
            "Potifolio",
            "Shajara",
        ],
        "learning_resources": [
            "Tarakilishi/vipakatalishi",
            "Kinasasauti",
            "Rununu",
            "Projekta",
            "Kamusi mbalimbali",
        ],
        "non_formal_activities": [
            "Kazi ya vikundi",
            "Vyama vya ushirika shuleni",
            "Mijadala inayohusu masuala mtambuko mbalimbali",
            "Ziara za nyanjani",
            "Kutagusana na vyombo vya habari na vifaa vingine vya kidijitali",
        ],
    },
    "Kuandika": {
        "assessment_methods": [
            "Kuandika tungo mbalimbali",
            "Wanafunzi kufanyiana tathmini",
            "Potifolio",
            "Shajara",
            "Mijadala kuhusu vidokezo vya insha",
        ],
        "learning_resources": [
            "Kielelezo cha insha ya masimulizi",
            "Kielelezo cha insha ya maelezo",
            "Nakala ya barua ya kirafiki",
            "Nakala ya barua rasmi",
        ],
        "non_formal_activities": [
            "Kazi ya vikundi",
            "Vyama vya ushirika shuleni",
            "Mijadala inayohusu masuala mtambuko mbalimbali",
            "Ziara za nyanjani",
            "Kutagusana na vyombo vya habari na vifaa vingine vya kidijitali",
        ],
    },
    "Sarufi": {
        "assessment_methods": [
            "Kutambua k.m. kwenye orodha",
            "Kuambatanisha maneno lengwa",
            "Kujaza mapengo",
            "Kutunga sentensi",
            "Kazi mradi",
        ],
        "learning_resources": [
            "Tarakilishi/vipakatalishi",
            "Kinasasauti",
            "Rununu",
            "Projekta",
            "Kapu maneno",
            "Mti maneno",
            "Kadi maneno",
            "Picha za vitu mbalimbali",
            "Michoro",
            "Chati",
            "Mabango",
            "Sanamu",
            "Nyenzo halisi",
        ],
        "non_formal_activities": [
            "Kazi ya vikundi",
            "Vyama vya ushirika shuleni",
            "Ziara za nyanjani",
            "Kutagusana na vyombo vya habari na vifaa vingine vya kidijitali",
        ],
    },
}

STRANDS = [
    {
        "order": 1,
        "title": "1.0 Usafi wa Mazingira",
        "sub_strands": [
            {
                "order": 1,
                "title": "1.1.1 Kusikiliza na Kujibu: Mjadala",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vipengele vya kuzingatia katika kusikiliza mjadala; "
                    "b) kutambua vipengele vya kuzingatia katika kuchangia mjadala; "
                    "c) kushiriki mjadala kwa kuzingatia vipengele vifaavyo katika kusikiliza na kuchangia mjadala; "
                    "d) kuchangamkia kushiriki katika mijadala ya miktadha mbalimbali."
                ),
                "key_inquiry_questions": "Je, unazingatia nini wakati wa kusikiliza na kuchangia mjadala?",
                "suggested_activities": (
                    "Kutambua vipengele vya kusikiliza na kuchangia mjadala; kusikiliza au kutazama mjadala "
                    "kuhusu suala lengwa katika kifaa cha kidijitali; kueleza vipengele vilivyozingatiwa; "
                    "kushiriki mjadala na wenzake."
                ),
            },
            {
                "order": 2,
                "title": "1.2.1 Kusoma kwa Ufahamu: Kifungu cha Simulizi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kudondoa habari mahususi katika kifungu cha simulizi; "
                    "b) kupanga matukio yanavyofuatana katika kifungu cha simulizi; "
                    "c) kufanya utabiri na ufasiri kutokana na kifungu cha simulizi; "
                    "d) kueleza maana ya msamiati kama ulivyotumiwa katika kifungu cha simulizi; "
                    "e) kuchangamkia kujibu maswali ya ufahamu ili kukuza uelewa wa habari."
                ),
                "key_inquiry_questions": "Unafanya nini ili kupata habari zilizo katika kifungu cha simulizi kwa usahihi?",
                "suggested_activities": (
                    "Kutambua na kudondoa habari mahususi; kupanga mfuatano wa matukio; kutabiri matukio "
                    "kutokana na picha au matukio; kufasiri habari; kueleza maana ya msamiati kimuktadha; "
                    "kutunga sentensi na kuzisoma au kuzituma mtandaoni."
                ),
            },
            {
                "order": 3,
                "title": "1.3.1 Viakifishi: Koloni na Semi koloni",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua alama ya koloni na semi koloni katika matini; "
                    "b) kueleza matumizi ya koloni na semi koloni katika matini; "
                    "c) kutumia alama ya koloni na semi koloni ipasavyo katika matini; "
                    "d) kufurahia matumizi yafaayo ya alama ya koloni na semi koloni katika matini mbalimbali."
                ),
                "key_inquiry_questions": (
                    "1. Je, alama ya koloni hutumiwa wapi katika maandishi? "
                    "2. Je, alama ya semi koloni hutumiwa vipi katika maandishi?"
                ),
                "suggested_activities": (
                    "Kutambua na kueleza matumizi ya koloni na semi koloni katika matini andishi au za kidijitali; "
                    "kusahihisha kifungu; kuandika sentensi au kifungu kifupi; kuwasomea wenzake, kusambaza "
                    "mtandaoni, na kumweleza mzazi au mlezi."
                ),
            },
            {
                "order": 4,
                "title": "1.4.1 Vihusishi: Vihusishi vya Mahali na Vihusishi vya Wakati",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vihusishi vya mahali na vya wakati katika matini; "
                    "b) kutumia vihusishi vya mahali na vya wakati ipasavyo katika matini; "
                    "c) kuchangamkia matumizi yafaayo ya vihusishi vya mahali na vya wakati katika matini mbalimbali."
                ),
                "key_inquiry_questions": (
                    "1. Je, ni wakati gani tunatumia vihusishi vya mahali? "
                    "2. Je, vihusishi vya wakati vinatumika wakati gani?"
                ),
                "suggested_activities": (
                    "Kutambua vihusishi vya mahali na wakati kutoka kapu maneno, mti maneno, chati, vitabu au tarakilishi; "
                    "kupigia mstari au kukolezea wino; kujaza nafasi; kutunga sentensi au vifungu vifupi "
                    "kuhusu usafi wa mazingira."
                ),
            },
        ],
    },
    {
        "order": 2,
        "title": "2.0 Mazoezi ya Viungo vya Mwili",
        "sub_strands": [
            {
                "order": 1,
                "title": "2.1.1 Kusikiliza kwa Kina: Sauti /b/ na /mb/",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutamka sauti /b/ na /mb/ ipasavyo ili kuzitofautisha kimatamshi; "
                    "b) kutamka vitanzandimi vyenye sauti /b/ na /mb/ ipasavyo; "
                    "c) kuunda vitanzandimi vyepesi vyenye sauti /b/ na /mb/; "
                    "d) kuchangamkia matamshi bora ya sauti /b/ na /mb/ katika mazungumzo ya kawaida."
                ),
                "key_inquiry_questions": "Kutamka maneno yenye sauti /b/ na /mb/ ipasavyo kuna umuhimu gani?",
                "suggested_activities": (
                    "Kutambua sauti /b/ na /mb/ katika maneno na vifungu; kusikiliza na kutamka vitanzandimi "
                    "vyepesi katika kifaa cha kidijitali (simu, redio); kubuni vitanzandimi na kuwasomea wenzake."
                ),
            },
            {
                "order": 2,
                "title": "2.2.1 Kusoma kwa Mapana: Matini ya kujichagulia",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kufafanua ujumbe wa matini aliyosoma; "
                    "b) kutambua msamiati uliotumiwa katika matini ya kujichagulia; "
                    "c) kutumia ipasavyo msamiati unaotokana na matini aliyosoma; "
                    "d) kujenga mazoea ya kusoma matini mbalimbali za kujichagulia."
                ),
                "key_inquiry_questions": (
                    "1. Unazingatia nini unapojichagulia matini ya kusoma? "
                    "2. Ni mambo gani unayofaa kufanya unaposoma matini ya kujichagulia?"
                ),
                "suggested_activities": (
                    "Kuteua na kusoma matini ya kujichagulia; kufafanua ujumbe kwa ufupi; kutafuta maana ya msamiati "
                    "kwenye kamusi; kutunga sentensi na kuwasilisha darasani; kusakura matini mtandaoni."
                ),
            },
            {
                "order": 3,
                "title": "2.3.1 Insha za Kiuamilifu: Barua ya Kirafiki",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua ujumbe unaoafiki katika kujibu barua ya kirafiki; "
                    "b) kueleza lugha inayofaa katika kujibu barua ya kirafiki; "
                    "c) kufafanua muundo unaofaa katika kujibu barua ya kirafiki; "
                    "d) kujibu barua ya kirafiki akizingatia ujumbe, lugha na muundo ufaao; "
                    "e) kujenga mazoea ya kujibu barua ya kirafiki katika maisha ya kila siku."
                ),
                "key_inquiry_questions": "Unazingatia nini unapojibu barua ya kirafiki?",
                "suggested_activities": (
                    "Kutambua ujumbe, kueleza lugha, na kujadili muundo wa kujibu barua ya kirafiki na wenzake; "
                    "kujibu barua ya kirafiki akizingatia ujumbe, lugha na muundo; kuwasomea wenzake."
                ),
            },
            {
                "order": 4,
                "title": "2.4.1 Vihusishi: Vihusishi vya -a Unganifu na Vihusishi vya Sababu",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vihusishi vya -a unganifu na vya sababu katika matini; "
                    "b) kutumia vihusishi vya -a unganifu na vya sababu ipasavyo katika matini; "
                    "c) kuchangamkia matumizi yafaayo ya vihusishi vya -a unganifu na vya sababu katika mawasiliano."
                ),
                "key_inquiry_questions": "Vihusishi vya -a unganifu na vya sababu vinatofautianaje?",
                "suggested_activities": (
                    "Kutambua vihusishi vya -a unganifu na vya sababu kutoka kapu maneno, mti maneno, chati "
                    "au tarakilishi; kupigia mstari au kukolezea wino katika vitabu/tarakilishi; kutunga sentensi "
                    "au vifungu vifupi kuhusu mazoezi ya viungo vya mwili; kumsomea mzazi au mlezi."
                ),
            },
        ],
    },
    {
        "order": 3,
        "title": "3.0 Utunzaji wa Wanyama",
        "sub_strands": [
            {
                "order": 1,
                "title": "3.1.1 Semi: Tashbihi, Sitiari na Methali",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya tashbihi, sitiari na methali ili kuzipambanua; "
                    "b) kutambua tashbihi, sitiari na methali katika matini ya fasihi simulizi; "
                    "c) kueleza matumizi ya tashbihi, sitiari na methali katika matini ya fasihi simulizi; "
                    "d) kutumia tashbihi, sitiari na methali katika uwasilishaji wa tungo za fasihi simulizi; "
                    "e) kuchangamkia matumizi ya tashbihi, sitiari na methali katika tungo za fasihi simulizi."
                ),
                "key_inquiry_questions": (
                    "1. Tunatumia mbinu gani za lugha katika kuwasilisha tungo za fasihi simulizi? "
                    "2. Kwa nini tunatumia tashbihi, sitiari na methali kuwasilisha tungo za fasihi simulizi?"
                ),
                "suggested_activities": (
                    "Kueleza maana na kutambua tashbihi, sitiari na methali kutoka tungo simulizi, kapu la semi "
                    "au kifaa cha kidijitali; kusakura mtandaoni na kujadili na mwenzake; kushiriki katika "
                    "uwasilishaji; kujadiliana na mzazi au mlezi."
                ),
            },
            {
                "order": 2,
                "title": "3.2.1 Kusoma kwa Kina: Ushairi (Sifa za ushairi)",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya shairi ili kulitofautisha na tungo nyingine; "
                    "b) kujadili sifa za ushairi kama utanzu wa fasihi andishi; "
                    "c) kueleza sifa za ushairi katika shairi; "
                    "d) kufurahia kuchambua ushairi kama utungo wa fasihi."
                ),
                "key_inquiry_questions": (
                    "1. Je, shairi ulilowahi kusoma lilikuwa linazungumzia nini? "
                    "2. Unavutiwa na nini unaposoma shairi?"
                ),
                "suggested_activities": (
                    "Kutafiti maana ya shairi vitabuni au mtandaoni; kujadili sifa za ushairi; kusoma mashairi "
                    "katika diwani iliyoteuliwa na mwalimu na kueleza sifa zake; kuwasomea wenzake."
                ),
            },
            {
                "order": 3,
                "title": "3.3.1 Insha za Kubuni: Masimulizi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vipengele vya kufafanulia ujumbe wa insha ya masimulizi; "
                    "b) kufafanua ujumbe wa insha ya masimulizi kupitia kwa utangulizi, kiini na hitimisho; "
                    "c) kufafanua ujumbe wa insha ya masimulizi kupitia kwa wahusika; "
                    "d) kuandika insha ya masimulizi kwa kuzingatia ujumbe na muundo ufaao; "
                    "e) kufurahia kufafanua ujumbe wa insha ya kusimulia ili kufanikisha maelezo."
                ),
                "key_inquiry_questions": "Unafanya nini unaposimulia jambo ili ujumbe wako upate kueleweka zaidi?",
                "suggested_activities": (
                    "Kutambua vipengele vya kufafanulia ujumbe; kusoma vielelezo vya insha ya masimulizi na "
                    "kufafanua ujumbe kupitia utangulizi, kiini, hitimisho na wahusika; kuandika insha "
                    "daftarinini au kifaa cha kidijitali; kuwasomea wenzake."
                ),
            },
            {
                "order": 4,
                "title": "3.4.1 Vihusishi: Vihusishi vilinganishi na Kihusishi na",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vihusishi vilinganishi na kihusishi na katika matini; "
                    "b) kutumia vihusishi vilinganishi na kihusishi na ipasavyo katika matini; "
                    "c) kuchangamkia kutumia vihusishi vilinganishi na kihusishi na katika mawasiliano ya kila siku."
                ),
                "key_inquiry_questions": "Vihusishi vilinganishi na kihusishi na huchangia vipi katika mawasiliano?",
                "suggested_activities": (
                    "Kuchopoa vihusishi vilinganishi na kihusishi na kutoka kapu maneno, mti maneno, chati "
                    "au tarakilishi; kupigia mstari au kukolezea wino; kutunga sentensi au vifungu; "
                    "kumtajia mzazi au mlezi katika mazingira ya nyumbani."
                ),
            },
        ],
    },
    {
        "order": 4,
        "title": "4.0 Utunzaji wa Maliasili",
        "sub_strands": [
            {
                "order": 1,
                "title": "4.1.1 Semi: Vitendawili na Nahau",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya vitendawili na nahau ili kuipambanua; "
                    "b) kutambua vitendawili na nahau katika matini; "
                    "c) kufafanua umuhimu wa vitendawili na nahau katika fasihi simulizi; "
                    "d) kutumia nahau ipasavyo katika mawasiliano; "
                    "e) kuwasilisha vitendawili kwa kuzingatia vipengele vya uwasilishaji wake; "
                    "f) kuchangamkia matumizi ya nahau na uwasilishaji wa vitendawili katika tungo za fasihi."
                ),
                "key_inquiry_questions": (
                    "1. Unazingatia nini unapowasilisha vitendawili? "
                    "2. Kwa nini tunatumia nahau katika mawasiliano?"
                ),
                "suggested_activities": (
                    "Kueleza maana na kutambua vitendawili na nahau katika matini ya fasihi simulizi; "
                    "kutafiti mtandaoni au maktabani; kujaza nafasi na kutunga sentensi kwa nahau; "
                    "kujadili na kuwasilisha vitendawili; kushirikiana na mzazi au mlezi."
                ),
            },
            {
                "order": 2,
                "title": "4.2.1 Kusoma kwa Ufasaha",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vipengele vya kuzingatia katika kusoma kwa ufasaha; "
                    "b) kusoma kifungu cha nathari akizingatia matamshi bora; "
                    "c) kusoma kifungu cha nathari akizingatia kasi ifaayo; "
                    "d) kusoma kifungu cha nathari akizingatia kiwango kifaacho cha sauti; "
                    "e) kusoma kifungu cha nathari akizingatia ishara za mwili zifaazo; "
                    "f) kujenga mazoea ya kusoma kwa ufasaha ili kufanikisha mawasiliano."
                ),
                "key_inquiry_questions": "Je, unaposoma kifungu chochote unazingatia mambo gani?",
                "suggested_activities": (
                    "Kutambua vipengele vya kusoma kwa ufasaha; kusoma kifungu cha nathari kwa matamshi bora, "
                    "kasi ifaayo (maneno sahihi yasiyopungua 110 kwa dakika), kiwango cha sauti na ishara "
                    "za mwili; kusakura mtandaoni na kuwasomea wenzake; kumsomea mzazi au mlezi."
                ),
            },
            {
                "order": 3,
                "title": "4.3.1 Insha za Kubuni: Masimulizi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya lugha ya kitamathali, matendo ya wahusika na mandhari ili kuibanisha; "
                    "b) kujadili lugha ya kitamathali, matendo ya wahusika na mandhari katika insha ya masimulizi; "
                    "c) kuandika insha ya masimulizi akizingatia lugha ya kitamathali, matendo ya wahusika na mandhari; "
                    "d) kufurahia kuandika insha za masimulizi akizingatia lugha ya kitamathali, matendo ya wahusika "
                    "na uchoraji wa mandhari ufaao ili kufanikisha mawasiliano."
                ),
                "key_inquiry_questions": "Je, unazingatia vipengele vipi unapoandika insha ya masimulizi?",
                "suggested_activities": (
                    "Kutambua na kusoma vielelezo vya lugha ya kitamathali, matendo ya wahusika na mandhari "
                    "kwenye matini andishi au za kidijitali; kuandika insha ya masimulizi kuhusu suala lengwa; "
                    "kuwasomea wenzake ili wachanganue."
                ),
            },
            {
                "order": 4,
                "title": "4.4.1 Nyakati na Hali: -ki- ya masharti na -ka- ya kufuatana kwa vitendo",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua -ki- ya masharti na -ka- ya kufuatana katika matini; "
                    "b) kutumia -ki- ya masharti na -ka- ya kufuatana ipasavyo katika matini; "
                    "c) kujenga mazoea ya kutumia ipasavyo -ki- ya masharti na -ka- ya kufuatana kwa vitendo "
                    "ili kufanikisha mawasiliano."
                ),
                "key_inquiry_questions": (
                    "1. -ki- ya masharti hutumiwa wakati gani katika sentensi? "
                    "2. -ka- ya kufuatana kwa vitendo hutumiwa wakati gani katika sentensi?"
                ),
                "suggested_activities": (
                    "Kutambua na kuchagua sentensi za hali ya masharti -ki- na -ka- ya kufuatana kutoka "
                    "vitabu, tarakilishi au chati kwa kuzikolezea wino au kuzipigia mstari; kutunga sentensi "
                    "au kifungu kifupi kuhusu utunzaji wa maliasili."
                ),
            },
        ],
    },
    {
        "order": 5,
        "title": "5.0 Mitazamo Hasi ya Kijinsia",
        "sub_strands": [
            {
                "order": 1,
                "title": "5.1.1 Ufahamu wa Kusikiliza",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya ufahamu wa kusikiliza; "
                    "b) kujadili kanuni za ufahamu wa kusikiliza; "
                    "c) kujadili vipengele vya ufahamu wa kusikiliza; "
                    "d) kushiriki katika ufahamu wa kusikiliza akizingatia vipengele vyake; "
                    "e) kuchangamkia kushiriki katika kusikiliza kwa ufahamu ili kukuza stadi ya kusikiliza."
                ),
                "key_inquiry_questions": (
                    "1. Je, ni mambo gani unayozingatia ili kupata ujumbe unaposikiliza matini? "
                    "2. Je, kusikiliza kwa ufahamu kuna faida zipi?"
                ),
                "suggested_activities": (
                    "Kueleza maana na kujadili kanuni na vipengele vya ufahamu wa kusikiliza; "
                    "kusikiliza ufahamu kutoka kwa mwalimu, mgeni mwalikwa au chombo cha kidijitali na kujibu maswali."
                ),
            },
            {
                "order": 2,
                "title": "5.2.1 Kusoma kwa Ufahamu",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kudondoa habari mahususi katika kifungu cha ufahamu; "
                    "b) kufanya utabiri na ufasiri kutokana na kifungu cha ufahamu; "
                    "c) kueleza maana ya msamiati kulingana na kifungu cha ufahamu; "
                    "d) kuchangamkia kusoma kwa ufahamu ili kukuza uelewa wa habari."
                ),
                "key_inquiry_questions": (
                    "1. Kwa nini tunasoma kifungu cha ufahamu? "
                    "2. Ni mambo gani tunayozingatia tunaposoma kifungu cha ufahamu?"
                ),
                "suggested_activities": (
                    "Kusoma kifungu cha ufahamu, kudondoa habari mahususi, kueleza kwa ufupi, kutabiri na kufasiri; "
                    "kuchopoa msamiati, kueleza maana kimuktadha na kutunga sentensi."
                ),
            },
            {
                "order": 3,
                "title": "5.3.1 Insha za Kiuamilifu: Shajara",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya shajara; "
                    "b) kujadili vipengele vya shajara; "
                    "c) kuandika shajara akizingatia vipengele vyake; "
                    "d) kuonea fahari matumizi ya shajara katika maisha ya kila siku."
                ),
                "key_inquiry_questions": "Kwa nini watu hutumia shajara?",
                "suggested_activities": (
                    "Kueleza maana ya shajara; kutafiti maktabani au mtandao salama na kusoma mifano; "
                    "kujadili vipengele na kuandika shajara (mambo ya kuandika, muundo na mtindo)."
                ),
            },
            {
                "order": 4,
                "title": "5.4.1 Hali za Masharti: -nge- na -ngali-",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya hali ya masharti; "
                    "b) kutambua matumizi ya hali ya masharti ya -nge- na -ngali- katika matini; "
                    "c) kutumia hali ya masharti -nge- na -ngali- ipasavyo katika matini; "
                    "d) kuchangamkia matumizi yafaayo ya hali ya masharti -nge- na -ngali- ili kukuza ufasaha wa lugha."
                ),
                "key_inquiry_questions": "Je, unapotaka kuonyesha hali ya masharti unatumia viambishi gani?",
                "suggested_activities": (
                    "Kutafiti maana na matumizi ya -nge- na -ngali-; kuchagua sentensi kutoka vitabu, tarakilishi "
                    "au chati; kutunga sentensi kuhusu mitazamo hasi ya kijinsia."
                ),
            },
        ],
    },
    {
        "order": 6,
        "title": "6.0 Usalama Barabarani",
        "sub_strands": [
            {
                "order": 1,
                "title": "6.1.1 Kusikiliza kwa Kufasiri",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya kusikiliza kwa kufasiri ili kuibanisha; "
                    "b) kueleza msimamo na mielekeo kuhusu ujumbe wa matini ya kusikiliza; "
                    "c) kulinganisha misimamo na mielekeo ya ujumbe wa matini aliyosikiliza na ile ya jamii yake; "
                    "d) kujenga mazoea ya kutambua msimamo na mielekeo katika matini mbalimbali."
                ),
                "key_inquiry_questions": "Ni misimamo gani iliyopo katika matini ulizowahi kuzisikiliza?",
                "suggested_activities": (
                    "Kutafiti maana ya kusikiliza kwa kufasiri; kusikiliza habari kuhusu usalama barabarani "
                    "katika kifaa cha kidijitali; kuchambua na kulinganisha misimamo; kutoa muhtasari."
                ),
            },
            {
                "order": 2,
                "title": "6.2.1 Kusoma kwa Kina: Ushairi (Maudhui na Dhamira)",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya maudhui na dhamira katika fasihi; "
                    "b) kujadili maudhui na dhamira katika shairi; "
                    "c) kuchambua shairi kwa kuzingatia maudhui na dhamira; "
                    "d) kuchangamkia usomaji wa kina wa mashairi ili kupata ujumbe wake."
                ),
                "key_inquiry_questions": "Je, mashairi uliyowahi kuyasoma yalizungumzia nini?",
                "suggested_activities": (
                    "Kutafiti maana ya maudhui na dhamira; kuchambua mashairi kuhusu data ya usalama barabarani "
                    "na usalama wa gari; kuwasilisha uchambuzi darasani."
                ),
            },
            {
                "order": 3,
                "title": "6.3.1 Insha za Kubuni: Methali",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya insha za methali ili kuipambanua; "
                    "b) kujadili vipengele vya insha ya methali; "
                    "c) kuandika insha ya methali kwa kuzingatia vipengele vya uandishi husika; "
                    "d) kufurahia kufasiri methali na kuziandikia insha zinazoafiki."
                ),
                "key_inquiry_questions": "Unahitaji kufanya nini unapoandika insha ya methali?",
                "suggested_activities": (
                    "Kueleza maana na kujadili vipengele vya insha ya methali; kuandika insha za methali "
                    "(k.v. haraka haraka haina baraka, msafiri ni aliye pwani, polepole ndio mwendo)."
                ),
            },
            {
                "order": 4,
                "title": "6.4.1 Vielezi: Vielezi vya namna na Vielezi vya wakati",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vielezi vya namna na vya wakati katika matini; "
                    "b) kutumia vielezi vya namna na vya wakati ipasavyo katika matini; "
                    "c) kuchangamkia kutumia vielezi vya namna na vya wakati katika matini."
                ),
                "key_inquiry_questions": (
                    "1. Ni vielezi vipi unavyovijua? "
                    "2. Vielezi huchangia vipi katika mawasiliano?"
                ),
                "suggested_activities": (
                    "Kuchopoa, kupigia mstari na kutenga vielezi vya namna na wakati; kutunga sentensi "
                    "kuhusu usalama barabarani; kumsomea mzazi au mlezi."
                ),
            },
        ],
    },
    {
        "order": 7,
        "title": "7.0 Huduma Katika Asasi za Kijamii",
        "sub_strands": [
            {
                "order": 1,
                "title": "7.1.1 Kusikiliza kwa Kutathmini",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya kusikiliza kwa kutathmini ili kuubainisha; "
                    "b) kujadili vipengele vya kuzingatia katika kusikiliza kwa kutathmini; "
                    "c) kutathmini ujumbe wa mzungumzaji; "
                    "d) kutathmini mtazamo wa msemaji kuhusu anachokizungumzia; "
                    "e) kueleza maana ya msamiati kama ulivyotumiwa katika matini; "
                    "f) kuchangamkia kushiriki katika kusikiliza kwa kuchanganua ili kuboresha mawasiliano."
                ),
                "key_inquiry_questions": "Unazingatia nini ili kupata ujumbe unaowasilishwa na mzungumzaji?",
                "suggested_activities": (
                    "Kusikiliza mazungumzo kuhusu mamlaka za usafiri na huduma za umma; kutoa maoni; "
                    "kusikiliza kinasa sauti au mgeni mwalikwa na kueleza maana ya msamiati."
                ),
            },
            {
                "order": 2,
                "title": "7.2.1 Ufupisho",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya ufupisho ili kuupambanua; "
                    "b) kujadili vipengele vya ufupisho wa kifungu; "
                    "c) kufupisha kifungu akizingatia vipengele vya ufupisho; "
                    "d) kujenga mazoea ya kuwasiliana kwa maelezo mafupi."
                ),
                "key_inquiry_questions": "Je, unazingatia nini unapotaka kueleza jambo kwa ufupi?",
                "suggested_activities": (
                    "Kutafiti maana na vipengele vya ufupisho; kusoma na kufupisha vifungu kuhusu asasi "
                    "za umma (mamlaka ya barabara, NEMA); kusakura mtandaoni na kumsomea mwenzake."
                ),
            },
            {
                "order": 3,
                "title": "7.3.1 Insha za Kubuni: Maelezo",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua lugha inayoathiri hisia mbalimbali katika insha ya maelezo; "
                    "b) kujadili umuhimu wa kutumia lugha inayoathiri hisia katika insha ya maelezo; "
                    "c) kutumia ipasavyo lugha inayoathiri hisia katika kuandika insha ya maelezo; "
                    "d) kufurahia kuandika insha yenye maelezo yanayojenga picha dhahiri."
                ),
                "key_inquiry_questions": "Je, ni nini kinafanya maelezo katika insha kudhihirika?",
                "suggested_activities": (
                    "Kutambua na kupigia mstari lugha inayoathiri hisia kwenye matini za kidijitali/vitabu; "
                    "kuandika insha ya maelezo ya kushawishi, kuburudisha, kupasha habari au kufunza."
                ),
            },
            {
                "order": 4,
                "title": "7.4.1 Vielezi: Vielezi vya mahali na Vielezi vya idadi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vielezi vya mahali na vya idadi katika matini; "
                    "b) kutumia vielezi vya mahali na vya idadi ipasavyo katika matini; "
                    "c) kuchangamkia kutumia vielezi vya mahali na vya idadi katika sentensi na vifungu."
                ),
                "key_inquiry_questions": (
                    "1. Ni mahali gani panaweza kutajwa na vielezi vya mahali? "
                    "2. Ni idadi gani zinazoweza kutajwa na vielezi vya idadi?"
                ),
                "suggested_activities": (
                    "Kuchopoa, kupigia mstari, kutenga na kujaza nafasi kwa vielezi vya mahali na idadi; "
                    "kutunga sentensi kuhusu huduma katika asasi za kijamii."
                ),
            },
        ],
    },
    {
        "order": 8,
        "title": "8.0 Misukosuko ya Kijamii",
        "sub_strands": [
            {
                "order": 1,
                "title": "8.1.1 Uzungumzaji wa Kushawishi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya uzungumzaji wa kushawishi ili kuupambanua; "
                    "b) kubainisha miktadha ya uzungumzaji wa kushawishi; "
                    "c) kujadili vipengele vya kuzingatia katika uzungumzaji wa kushawishi; "
                    "d) kufanya mazungumzo ya kushawishi akizingatia vipengele vyake; "
                    "e) kujenga mazoea ya kuwasilisha hoja kwa mazungumzo yanayoshawishi hadhira."
                ),
                "key_inquiry_questions": (
                    "1. Ni lini tunatumia mazungumzo ya kushawishi? "
                    "2. Utafanya nini ili mazungumzo yako yawe na ushawishi kwa wengine?"
                ),
                "suggested_activities": (
                    "Kutafiti maana, miktadha na vipengele vya uzungumzaji wa kushawishi; kubuni na kuwasilisha "
                    "mazungumzo mepesi; kusikiliza kifaa cha kidijitali au mgeni mwalikwa."
                ),
            },
            {
                "order": 2,
                "title": "8.2.1 Kusoma kwa Kina: Ushairi (Mandhari na Muundo)",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya mandhari katika fasihi; "
                    "b) kutambua mandhari mbalimbali katika shairi; "
                    "c) kueleza umuhimu wa mandhari katika shairi; "
                    "d) kufafanua vipengele vya muundo katika shairi; "
                    "e) kuchambua shairi kwa kuzingatia mandhari na muundo; "
                    "f) kuchangamkia nafasi ya mandhari na muundo katika shairi."
                ),
                "key_inquiry_questions": (
                    "1. Je, mashairi uliyosoma yana mandhari ya aina gani? "
                    "2. Vipengele vya muundo vinahusu nini?"
                ),
                "suggested_activities": (
                    "Kutafiti maana ya mandhari; kusoma na kughani mashairi kutambua mandhari na muundo; "
                    "kuchambua mashairi katika diwani na kuwasilisha."
                ),
            },
            {
                "order": 3,
                "title": "8.3.1 Viakifishi: Mabano na Kistari kifupi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua matumizi ya mabano na kistari kifupi katika matini; "
                    "b) kutumia mabano na kistari kifupi ipasavyo katika matini; "
                    "c) kujenga mazoea ya kutumia ipasavyo mabano na kistari kifupi katika matini."
                ),
                "key_inquiry_questions": (
                    "1. Je, mabano hutumiwa vipi katika matini? "
                    "2. Je, kistari kifupi hutumiwa vipi katika matini?"
                ),
                "suggested_activities": (
                    "Kutambua matumizi ya mabano na kistari kifupi; kusahihisha kifungu; kuandika "
                    "maneno, sentensi au vifungu vifupi na kusambaza mtandaoni."
                ),
            },
            {
                "order": 4,
                "title": "8.4.1 Ngeli na Upatanisho wa Kisarufi: Ngeli ya U-ZI na YA-YA",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua viambishi vya upatanisho wa kisarufi vya ngeli ya U-ZI na YA-YA katika sentensi; "
                    "b) kutambua nomino za ngeli ya U-ZI na YA-YA katika matini; "
                    "c) kutumia nomino za ngeli ya U-ZI na YA-YA kwa kuzingatia upatanisho ufaao; "
                    "d) kuchangamkia upatanisho ufaao wa ngeli ya U-ZI na YA-YA."
                ),
                "key_inquiry_questions": "Ni vitu gani katika mazingira yako vyenye majina yaliyo katika ngeli ya U-ZI na YA-YA?",
                "suggested_activities": (
                    "Kutambua viambishi na nomino za U-ZI na YA-YA; kujaza nafasi na kutunga sentensi "
                    "kuhusu misukosuko ya kijamii; kumsomea mzazi au mlezi."
                ),
            },
        ],
    },
    {
        "order": 9,
        "title": "9.0 Matumizi ya Vifaa vya Kidijitali Katika Biashara",
        "sub_strands": [
            {
                "order": 1,
                "title": "9.1.1 Kusikiliza kwa Kina: Sauti /j/ na /nj/",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua sauti /j/ na /nj/ katika maneno; "
                    "b) kutamka maneno yenye sauti /j/ na /nj/ ipasavyo; "
                    "c) kubuni vitanzandimi vinavyohusisha sauti /j/ na /nj/; "
                    "d) kuchangamkia matamshi bora ya sauti /j/ na /nj/."
                ),
                "key_inquiry_questions": "Ni maneno yapi unayoyajua yaliyo na sauti /j/ na /nj/?",
                "suggested_activities": (
                    "Kutambua na kutamka sauti /j/ na /nj/; kusikiliza na kubuni vitanzandimi katika "
                    "kifaa cha kidijitali; kushiriki mazungumzo na mzazi au mlezi."
                ),
            },
            {
                "order": 2,
                "title": "9.2.1 Kusoma kwa Ufahamu: Kifungu cha kushawishi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kudondoa habari mahususi katika kifungu cha kushawishi; "
                    "b) kueleza maana za maneno kama yalivyotumiwa katika kifungu cha kushawishi; "
                    "c) kuchangamkia usomaji wa kifungu cha kushawishi ili kukuza hamu ya ujifunzaji."
                ),
                "key_inquiry_questions": "Ni mambo gani unazingatia unaposoma kifungu cha kushawishi?",
                "suggested_activities": (
                    "Kudondoa habari mahususi na kueleza lugha shawishi; kujibu maswali, kutoa muhtasari "
                    "na kutafiti matini mtandaoni."
                ),
            },
            {
                "order": 3,
                "title": "9.3.1 Insha za Kubuni: Masimulizi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vipengele vya ukuzaji wa wazo baina ya aya za insha ya masimulizi; "
                    "b) kueleza ukuzaji wa wazo baina ya aya za insha ya masimulizi; "
                    "c) kuandika insha ya masimulizi inayozingatia ukuzaji wa wazo baina ya aya; "
                    "d) kufurahia kuandika insha za masimulizi zinazozingatia ukuzaji wa wazo baina ya aya."
                ),
                "key_inquiry_questions": "Je, unawezaje kulikuza wazo baina ya aya za insha ya masimulizi?",
                "suggested_activities": (
                    "Kutambua na kueleza ukuzaji wa wazo baina ya aya; kuandika vidokezo na insha ya "
                    "masimulizi; kusahihishana na wenzake."
                ),
            },
            {
                "order": 4,
                "title": "9.4.1 Ngeli na Upatanisho wa Kisarufi: Ngeli ya LI, KU, PA-KU-MU",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua viambishi vya upatanisho wa kisarufi vya ngeli ya LI, KU na PA-KU-MU; "
                    "b) kutambua nomino za ngeli ya LI, KU na PA-KU-MU katika matini; "
                    "c) kutumia nomino za ngeli ya LI, KU na PA-KU-MU kwa kuzingatia upatanisho ufaao; "
                    "d) kuchangamkia matumizi yafaayo ya ngeli ya LI, KU na PA-KU-MU."
                ),
                "key_inquiry_questions": "Ni vitu gani katika mazingira yako vyenye majina yaliyo katika ngeli ya LI, KU na PA-KU-MU?",
                "suggested_activities": (
                    "Kutambua viambishi na nomino za LI, KU na PA-KU-MU; kujaza nafasi na kutunga sentensi "
                    "kuhusu matumizi ya vifaa vya kidijitali katika biashara."
                ),
            },
        ],
    },
    {
        "order": 10,
        "title": "10.0 Kukabiliana na Msongo wa Mawazo",
        "sub_strands": [
            {
                "order": 1,
                "title": "10.1.1 Mazungumzo: Malumbano ya utani",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya malumbano ya utani kama kipera cha mazungumzo; "
                    "b) kujadili sifa za malumbano ya utani; "
                    "c) kutambua vipengele vya uwasilishaji wa malumbano ya utani; "
                    "d) kuwasilisha malumbano ya utani kwa kuzingatia vipengele vifaavyo; "
                    "e) kuchangamkia uwasilishaji wa malumbano ya utani."
                ),
                "key_inquiry_questions": "Malumbano ya utani huzungumzia nini?",
                "suggested_activities": (
                    "Kutafiti maana, sifa na vipengele vya malumbano ya utani; kusikiliza na kuwasilisha "
                    "malumbano ya utani; kumweleza mzazi au mlezi."
                ),
            },
            {
                "order": 2,
                "title": "10.2.1 Kusoma kwa Kina: Ushairi (Wahusika katika shairi)",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya wahusika katika fasihi; "
                    "b) kutambua wahusika katika shairi; "
                    "c) kujadili sifa za wahusika katika shairi; "
                    "d) kuchambua shairi kwa kuzingatia sifa za wahusika; "
                    "e) kujenga mazoea ya kuchambua wahusika katika mashairi."
                ),
                "key_inquiry_questions": "Ni wahusika gani uliokumbana nao katika mashairi uliyowahi kuyasoma?",
                "suggested_activities": (
                    "Kutafiti maana ya wahusika (k.v. nafsineni); kuchambua sifa za wahusika kutokana na "
                    "tabia, matendo, maelezo, sura na umbo; kuigiza wahusika."
                ),
            },
            {
                "order": 3,
                "title": "10.3.1 Barua Rasmi ya Kuomba Kazi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya barua rasmi ya kuomba kazi; "
                    "b) kutambua vipengele vya barua rasmi ya kuomba kazi; "
                    "c) kuandika barua rasmi ya kuomba kazi akizingatia vipengele vyake; "
                    "d) kujenga mazoea ya kuandika barua rasmi ya kuomba kazi ipasavyo."
                ),
                "key_inquiry_questions": "Je, unazingatia nini unapoandika barua rasmi ya kuomba kazi?",
                "suggested_activities": (
                    "Kueleza maana, muundo na ujumbe wa barua rasmi ya kuomba kazi; kuandika daftarinini "
                    "au kifaa cha kidijitali; kusambaza mtandaoni na kumsomea mzazi au mlezi."
                ),
            },
            {
                "order": 4,
                "title": "10.4.1 Vinyume vya Vihusishi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya vinyume vya vihusishi; "
                    "b) kutambua vinyume vya vihusishi katika matini; "
                    "c) kutumia vinyume vya vihusishi ipasavyo katika matini; "
                    "d) kujenga mazoea ya kutumia ipasavyo vinyume vya vihusishi."
                ),
                "key_inquiry_questions": "Kwa nini tunatumia vinyume vya vihusishi katika mawasiliano?",
                "suggested_activities": (
                    "Kutambua, kuchagua, kujaza nafasi na kuandika upya sentensi kwa vinyume vya vihusishi; "
                    "kutunga sentensi kuhusu kukabiliana na msongo wa mawazo."
                ),
            },
        ],
    },
    {
        "order": 11,
        "title": "11.0 Haki za Kibinadamu",
        "sub_strands": [
            {
                "order": 1,
                "title": "11.1.1 Uzungumzaji Katika Sherehe",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya uzungumzaji katika sherehe; "
                    "b) kutambua miktadha katika jamii ambapo uzungumzaji katika sherehe hufanywa; "
                    "c) kujadili ujumbe tofautitofauti unaoafiki miktadha mbalimbali ya sherehe; "
                    "d) kujadili vipengele vya kuzingatia katika uzungumzaji katika muktadha wa sherehe; "
                    "e) kutoa mazungumzo katika muktadha wa sherehe kwa kutumia vipengele vifaavyo; "
                    "f) kuchangamkia mazungumzo yafaayo katika miktadha ya sherehe."
                ),
                "key_inquiry_questions": "Ni mambo gani ya kuzingatia wakati wa kuzungumza katika muktadha wa sherehe?",
                "suggested_activities": (
                    "Kutafiti ujumbe na vipengele vya uzungumzaji katika sherehe; kusikiliza mifano na "
                    "kuigiza uzungumzaji katika miktadha ya sherehe."
                ),
            },
            {
                "order": 2,
                "title": "11.2.1 Kusoma kwa Mapana: Matini ya kujichagulia",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kuteua matini ya kusoma ya kiwango chake; "
                    "b) kueleza ujumbe katika matini ya kujichagulia; "
                    "c) kutambua maana ya msamiati na matumizi mengine ya lugha; "
                    "d) kutumia msamiati aliojifunza ipasavyo katika sentensi; "
                    "e) kufurahia kusoma matini ya kujichagulia ili kujenga ufasaha wa lugha."
                ),
                "key_inquiry_questions": (
                    "1. Unazingatia nini unapochagua matini ya kusoma? "
                    "2. Ni mambo gani unayoyazingatia wakati wa kusoma matini ya kujichagulia?"
                ),
                "suggested_activities": (
                    "Kuchagua na kusoma matini; kujenga rekodi ya msamiati katika kitabu au shajara; "
                    "kutoa muhtasari, kusakura mtandaoni na kumsomea mzazi au mlezi."
                ),
            },
            {
                "order": 3,
                "title": "11.3.1 Insha za Kubuni: Maelezo",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kujadili mitazamo katika insha za maelezo; "
                    "b) kuandika insha ya maelezo akizingatia mtazamo mahususi; "
                    "c) kufurahia kuandika insha za maelezo zinazoonyesha mitazamo mahususi."
                ),
                "key_inquiry_questions": "Je, ni mambo gani ya kuzingatia katika kuandika insha ya maelezo?",
                "suggested_activities": (
                    "Kutambua na kueleza mitazamo ya kimaelezo; kuandika vidokezo na insha ya maelezo; "
                    "kusambaza mtandaoni na kumsomea mzazi, mlezi au mwenzake."
                ),
            },
            {
                "order": 4,
                "title": "11.4.1 Mnyambuliko wa Vitenzi: Kauli ya Kutendana, Kutendeana na Kutendesha",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua viambishi vya kauli ya kutendana, kutendeana na kutendesha katika vitenzi; "
                    "b) kutumia vitenzi katika kauli ya kutendana, kutendeana na kutendesha ipasavyo; "
                    "c) kuchangamkia kutumia vitenzi katika kauli hizo ili kufanikisha mawasiliano."
                ),
                "key_inquiry_questions": "Kwa nini ni muhimu kujifunza kauli za vitenzi?",
                "suggested_activities": (
                    "Kutambua, kutenga, kugeuza na kujaza mapengo kwa vitenzi vya kutendana, kutendeana na "
                    "kutendesha; kutunga sentensi kuhusu haki za kibinadamu."
                ),
            },
        ],
    },
    {
        "order": 12,
        "title": "12.0 Magonjwa Yanayotokana na Mienendo ya Maisha",
        "sub_strands": [
            {
                "order": 1,
                "title": "12.1.1 Ufahamu wa Kusikiliza: Matini ya kusikiliza",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza habari katika matini ya kusikiliza; "
                    "b) kukadiria maana ya msamiati mahususi na vifungu katika matini ya kusikiliza; "
                    "c) kuchanganua mitazamo na maoni katika matini ya kusikiliza; "
                    "d) kufurahia kusikiliza matini za kusikiliza ili kupata habari mahususi."
                ),
                "key_inquiry_questions": "Je, unazingatia nini ili kufanikisha ufahamu wa kusikiliza?",
                "suggested_activities": (
                    "Kueleza hoja muhimu, kukadiria maana ya msamiati na kujadili mitazamo; "
                    "kushirikisha mzazi, mlezi au mwenzake."
                ),
            },
            {
                "order": 2,
                "title": "12.2.1 Kusoma kwa Ufasaha",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kusoma kifungu kwa kuzingatia matamshi bora; "
                    "b) kusoma kifungu kwa kasi ifaayo; "
                    "c) kusoma kifungu kwa kutumia sauti ipasavyo; "
                    "d) kusoma kifungu kwa kuambatanisha ishara zifaazo; "
                    "e) kujenga mazoea ya kusoma vifungu kwa kuzingatia vipengele vya usomaji ufaao."
                ),
                "key_inquiry_questions": "Je, unazingatia nini unaposoma kifungu cha nathari?",
                "suggested_activities": (
                    "Kutazama video za usomaji ufasaha; kusoma makala kwa kasi ifaayo (maneno sahihi "
                    "yasiyopungua 115 kwa dakika), kiwango cha sauti, kiimbo na ishara; kumsomea mzazi au mlezi."
                ),
            },
            {
                "order": 3,
                "title": "12.3.1 Hotuba ya Kushawishi",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya hotuba ya kushawishi ili kuitofautisha na aina nyingine; "
                    "b) kujadili vipengele vya kuzingatia katika uandishi wa hotuba ya kushawishi; "
                    "c) kuandika hotuba ya kushawishi akizingatia vipengele vifaavyo; "
                    "d) kuchangamkia kuandika ipasavyo hotuba ya kushawishi."
                ),
                "key_inquiry_questions": "Unazingatia nini ili kufanya hotuba kuwa na ushawishi kwa wasomaji?",
                "suggested_activities": (
                    "Kutafiti, kutambua na kujadili vipengele vya hotuba ya kushawishi; kujadili vidokezo, "
                    "kuandika hotuba na kusambaza mtandaoni."
                ),
            },
            {
                "order": 4,
                "title": "12.4.1 Aina za Sentensi: Sentensi tata",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya sentensi tata ili kuitofautisha na aina nyingine; "
                    "b) kutambua sentensi tata katika matini; "
                    "c) kuchambua maana mbalimbali ya sentensi tata; "
                    "d) kujenga ujuzi wa kuchanganua maana mbalimbali katika sentensi tata."
                ),
                "key_inquiry_questions": "Nini kinafanya sentensi kuwa tata?",
                "suggested_activities": (
                    "Kutoa maelezo, kutambua na kuchambua maana tofauti za sentensi tata; kutunga sentensi "
                    "kuhusu magonjwa yanayotokana na mienendo ya maisha."
                ),
            },
        ],
    },
    {
        "order": 13,
        "title": "13.0 Mshikamano wa Kijamii",
        "sub_strands": [
            {
                "order": 1,
                "title": "13.1.1 Mazungumzo: Mawaidha",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya mawaidha ili kuipambanua; "
                    "b) kujadili ujumbe na sifa za mawaidha ya kifasihi; "
                    "c) kueleza vipengele vya uwasilishaji wa mawaidha; "
                    "d) kutambua washiriki katika mawaidha ya fasihi simulizi; "
                    "e) kuchambua sifa za washiriki; "
                    "f) kuwasilisha mawaidha kwa kuzingatia vipengele vifaavyo; "
                    "g) kufurahia kushiriki katika uchanganuzi wa wahusika."
                ),
                "key_inquiry_questions": "Mawaidha hushirikisha kina nani?",
                "suggested_activities": (
                    "Kutafiti na kujadili ujumbe, sifa na washiriki (fanani na hadhira); kutunga na "
                    "kuwasilisha mawaidha; kusikiliza mawaidha ya mzazi au mlezi."
                ),
            },
            {
                "order": 2,
                "title": "13.2.1 Kusoma kwa Kina: Ushairi (Mbinu za lugha)",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua mbinu za lugha katika fasihi; "
                    "b) kuchanganua matumizi ya lugha katika mashairi; "
                    "c) kutumia mbinu mbalimbali za lugha katika mashairi; "
                    "d) kuchambua shairi kwa kuzingatia mbinu mbalimbali za lugha; "
                    "e) kuchangamkia matumizi ya lugha katika ushairi."
                ),
                "key_inquiry_questions": "Matumizi ya lugha katika shairi yana umuhimu gani kwa msomaji?",
                "suggested_activities": (
                    "Kutafiti na kujadili mbinu za lugha; kutunga shairi jepesi (lisilozidi beti tatu); "
                    "kuchambua mashairi katika diwani."
                ),
            },
            {
                "order": 3,
                "title": "13.3.1 Insha za Kubuni: Maelezo",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya insha ya maelezo kuhusu hali; "
                    "b) kutambua vipengele vya insha ya maelezo kuhusu hali; "
                    "c) kuandika insha ya maelezo kuhusu hali akizingatia vipengele vyake; "
                    "d) kufurahia kutunga insha za maelezo kuhusu hali."
                ),
                "key_inquiry_questions": "Je, ni mambo gani ya kuzingatia katika kuandika insha ya maelezo kuhusu hali?",
                "suggested_activities": (
                    "Kujadili dhana na vipengele vya insha ya maelezo kuhusu hali; kuandika kwa kutumia "
                    "tarakilishi; kumtumia mwenzake na kumsomea mzazi au mlezi."
                ),
            },
            {
                "order": 4,
                "title": "13.4.1 Ukanushaji: Hali ya masharti -nge-, -ngali- na -ki-",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua ukanushaji wa hali ya masharti -nge-, -ngali- na -ki- katika matini; "
                    "b) kutumia hali ya ukanushaji wa hali ya masharti ipasavyo katika matini; "
                    "c) kuchangamkia matumizi sahihi ya ukanushaji katika maisha ya kila siku."
                ),
                "key_inquiry_questions": "Ni nini kinachoonyesha kuwa sentensi iko katika hali ya masharti?",
                "suggested_activities": (
                    "Kutambua na kukanusha sentensi katika hali ya masharti -nge-, -ngali- na -ki-; "
                    "kutunga sentensi na kifungu kuhusu mshikamano wa kijamii."
                ),
            },
        ],
    },
    {
        "order": 14,
        "title": "14.0 Matumizi ya Kodi",
        "sub_strands": [
            {
                "order": 1,
                "title": "14.1.1 Mazungumzo: Mawaidha",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua vipengele vya lugha vinavyotumika katika mawaidha; "
                    "b) kujadili umuhimu wa vipengele vya lugha vinavyotumika katika mawaidha; "
                    "c) kujadili ishara zifaazo katika kutoa mawaidha; "
                    "d) kutoa mawaidha kwa kuzingatia vipengele vya lugha na ishara zifaazo; "
                    "e) kuonea fahari utoaji wa mawaidha katika maisha ya kila siku."
                ),
                "key_inquiry_questions": "Unazingatia nini unapotoa mawaidha?",
                "suggested_activities": (
                    "Kutambua vipengele vya lugha na ishara zifaazo; kutoa mawaidha kuhusu matumizi ya kodi; "
                    "kusakura mtandaoni na kumweleza mzazi, mlezi au mwenzake."
                ),
            },
            {
                "order": 2,
                "title": "14.2.1 Kusoma kwa Ufahamu: Kifungu cha mjadala",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kudondoa habari mahususi katika kifungu cha mjadala; "
                    "b) kueleza maana ya msamiati na vifungu kama vilivyotumiwa; "
                    "c) kuchanganua mitazamo katika kifungu cha mjadala; "
                    "d) kufurahia kusoma kwa ufahamu ili kukuza uelewa wa habari."
                ),
                "key_inquiry_questions": "Ni mambo gani hujidhihirisha katika kifungu cha mjadala?",
                "suggested_activities": (
                    "Kudondoa habari mahususi, kujadili maana ya msamiati na kuchanganua mitazamo; "
                    "kusakura mtandaoni na kumweleza mzazi, mlezi au mwenzake."
                ),
            },
            {
                "order": 3,
                "title": "14.3.1 Insha za Kiuamilifu: Shajara",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kujadili umuhimu wa shajara; "
                    "b) kueleza aina za shajara ili kuzibainisha; "
                    "c) kuandika aina za shajara akizingatia vipengele vyake; "
                    "d) kuonea fahari matumizi ya shajara katika maisha ya kila siku."
                ),
                "key_inquiry_questions": "Unazingatia nini unapoandika shajara?",
                "suggested_activities": (
                    "Kutafiti umuhimu, aina na vipengele vya shajara; kuandika aina za shajara na "
                    "kuwasomea wenzake."
                ),
            },
            {
                "order": 4,
                "title": "14.4.1 Udogo na Ukubwa wa Nomino",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kutambua hali ya udogo na ukubwa katika nomino; "
                    "b) kutumia nomino katika hali ya udogo na ukubwa ipasavyo katika matini; "
                    "c) kuchangamkia kutumia kwa ufasaha nomino katika hali ya udogo na ukubwa."
                ),
                "key_inquiry_questions": "Ni maneno gani unayoyajua yaliyo katika hali ya udogo na ukubwa?",
                "suggested_activities": (
                    "Kuchopoa nomino, kutambua viambishi, kuambatanisha wastani/udogo/ukubwa na kujaza "
                    "nafasi; kutunga sentensi kuhusu matumizi ya kodi."
                ),
            },
        ],
    },
    {
        "order": 15,
        "title": "15.0 Maadili ya Kitaifa",
        "sub_strands": [
            {
                "order": 1,
                "title": "15.1.1 Kusikiliza kwa Kutathmini",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kueleza maana ya kusikiliza kwa kutathmini; "
                    "b) kujadili vipengele vya kuzingatia katika kutathmini mazungumzo; "
                    "c) kusikiliza mazungumzo na kuyatathmini kwa kuzingatia vipengele vifaavyo; "
                    "d) kuchangamkia kutathmini mazungumzo ili kuimarisha mawasiliano."
                ),
                "key_inquiry_questions": (
                    "1. Kusikiliza kwa kutathmini mazungumzo kuna umuhimu gani? "
                    "2. Unazingatia nini katika kutathmini ufaafu wa mazungumzo?"
                ),
                "suggested_activities": (
                    "Kutafiti na kujadili vipengele vya kutathmini; kusikiliza mwalimu, mgeni mwalikwa "
                    "au vifaa vya kidijitali; kushiriki na mzazi au mlezi."
                ),
            },
            {
                "order": 2,
                "title": "15.2.1 Ufupisho",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kujadili vipengele vya kuzingatia katika ufupisho wa habari katika matini; "
                    "b) kuandika ufupisho wa habari kwa kuzingatia vipengele vifaavyo; "
                    "c) kufurahia kufupisha habari kwa usahihi katika miktadha mbalimbali."
                ),
                "key_inquiry_questions": "Unazingatia nini ili kuandika ufupisho ufaao?",
                "suggested_activities": (
                    "Kujadili maelekezo ya ufupisho, kueleza kwa maneno yake, kudondoa mifano na maelezo "
                    "ya ziada, mpangilio wenye muwala; kuandika na kumsomea mzazi, mlezi au mwenzake."
                ),
            },
            {
                "order": 3,
                "title": "15.3.1 Kujibu Baruapepe",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kujadili vipengele vya kuzingatia katika kujibu baruapepe; "
                    "b) kujibu baruapepe kwa kuzingatia vipengele vifaavyo; "
                    "c) kujenga mazoea ya kujibu baruapepe ipasavyo."
                ),
                "key_inquiry_questions": (
                    "1. Je, ni mambo gani ya kuzingatia unapoandika baruapepe? "
                    "2. Je, ni mambo gani ya kuzingatia katika kujibu baruapepe?"
                ),
                "suggested_activities": (
                    "Kujadili vipengele, lugha na vidokezo; kuandika baruapepe kwenye tarakilishi, "
                    "kusambaza mtandaoni na kumweleza mzazi, mlezi au mwenzake."
                ),
            },
            {
                "order": 4,
                "title": "15.4.1 Usemi Halisi na Usemi wa Taarifa",
                "suggested_lessons": 2,
                "learning_outcomes": (
                    "a) kujadili kanuni za kubadilisha usemi halisi kuwa usemi wa taarifa; "
                    "b) kutumia usemi halisi na usemi wa taarifa ipasavyo katika matini; "
                    "c) kuchangamkia matumizi ya usemi halisi na usemi wa taarifa katika mawasiliano ya kila siku."
                ),
                "key_inquiry_questions": (
                    "1. Usemi halisi unatofautianaje na usemi wa taarifa? "
                    "2. Unazingatia nini unapoandika usemi halisi? "
                    "3. Unazingatia nini unapoandika usemi wa taarifa?"
                ),
                "suggested_activities": (
                    "Kujadili kanuni, kugeuza sentensi baina ya usemi halisi na usemi wa taarifa, "
                    "mchezo wa kuchopoa kadi vikundini, na kutunga sentensi kuhusu maadili ya kitaifa."
                ),
            },
        ],
    },
]