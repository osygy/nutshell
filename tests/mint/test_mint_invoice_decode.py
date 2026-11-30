"""`bolt11.decode` gives the same fields with bitstring 4 as with bitstring 3.1.9.

bolt11 reads an invoice's tagged fields through bitstring. The expected values below were
decoded with bitstring 3.1.9, the version Nutshell 0.22.1 locks: the fake wallet's invoices,
invoices with route hints, fallback addresses, feature bits, a payee, metadata and other
networks, and the real invoices from Nutshell's other tests."""

import bolt11
import pytest
from bolt11.exceptions import Bolt11Bech32InvalidException


def fields(invoice: str) -> dict:
    b = bolt11.decode(invoice)
    return {
        "currency": b.currency,
        "amount_msat": b.amount_msat,
        "date": b.date,
        "payment_hash": b.payment_hash,
        "payment_secret": b.payment_secret,
        "description": b.description,
        "description_hash": b.description_hash,
        "expiry": b.expiry,
        "min_final_cltv_expiry": b.min_final_cltv_expiry,
        "payee": b.payee,
        "metadata": b.metadata,
        "features": None if b.features is None else b.features.data.bin,
        "route_hints": [[tuple(r) for r in h.routes] for h in b.route_hints],
        "fallback": None if b.fallback is None else b.fallback.address,
    }


CASES = [
    (
        "lnbc80n1p4sm9589qypqqqdq2d4jkcapqxqxqrrsssp5zmvecnlm5yw38e6fu52rgt4076agujla0rhz9v8xzg9jhqd0hw2spp5v72mj23z6re68m5tvr88wez0p6l2gcnk6clwfzjj0klyknw0l55se0vl73j23t0d0e0cevx6q9nagwa6gnq5r7uyhnxndvm54a4yz044hs0ykuu8qp4wqetnezha8l2xn6gxvardpne2xfvhtf9x32qsysgp8upes6",
        {
            "currency": "bc",
            "amount_msat": 8000,
            "date": 1796052615,
            "payment_hash": "6795b92a22d0f3a3ee8b60ce77644f0ebea46276d63ee48a527dbe4b4dcffd29",
            "payment_secret": "16d99c4ffba11d13e749e514342eaff6ba8e4bfd78ee22b0e6120b2b81afbb95",
            "description": "melt 0",
            "description_hash": None,
            "expiry": 3600,
            "min_final_cltv_expiry": 18,
            "payee": "02aae401c1c1665b563bab29c1bc1cc7088fd4968fc5ee90d29a32ffe57e236c43",
            "metadata": None,
            "features": "00001000000000000000",
            "route_hints": [],
            "fallback": None,
        },
    ),
    (
        "lnbc1pj48ugqpp5axurt6makkr5dlnwlqgvj2w3yc2s0nafd4jwh66lklrfcvpxkxnqsp52ejyqx4y28fw9r5n6v72wqcx3a9275lnkz7pn459c06vr9702frqhp5c7adn8p9ury69cufum0gzxwqxh7dz2qavwuw08a06sgdcxylu3xs9qrsgqfppqw508d6qejxtdg4y5r3zarvary0c5xw7knz6nujrj0eulursqwmq7nm4kzvx5ul9gcmkaav2t4wvxgx68dkcx2pm8gjhtf0rrdhsk8ststt9g6pxkv85xmsdwq8tsrp0nhusvcqsphytvuh",
        {
            "currency": "bc",
            "amount_msat": None,
            "date": 1700000000,
            "payment_hash": "e9b835eb7db58746fe6ef810c929d1261507cfa96d64ebeb5fb7c69c3026b1a6",
            "payment_secret": "5664401aa451d2e28e93d33ca703068f4aaf53f3b0bc19d685c3f4c197cf5246",
            "description": None,
            "description_hash": "c7bad99c25e0c9a2e389e6de8119c035fcd1281d63b8e79fafd410dc189fe44d",
            "expiry": 3600,
            "min_final_cltv_expiry": 18,
            "payee": "02e1a06fb92993ee7c1824da442006c28351d947a7d832d4f189086bb2526ce3a4",
            "metadata": None,
            "features": "100000100000000",
            "route_hints": [],
            "fallback": "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4",
        },
    ),
    (
        "lnbc10p1pj4grugpp5uc40wgjky4e69js7np29ayvxqc8m9vkyc3pa63hx79vp27q4mssqsp5ve6ghgd94hzhnmfv9jycx7lzzhkrguknad3e8mra4mgu8g7hqa7qdz60pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0qfpp3qjmp7lwpagxun9pygexvgpjdc4jdj85fe65qfu78d8d6wgcmpek94efnfpamk8z39t9jyc86vf458rp6f069ghzwg2e7yadamke3xupptvwmstxyyjevvq0m8v90wdf6utjyrqcpns6jy7",
        {
            "currency": "bc",
            "amount_msat": 1,
            "date": 1700007816,
            "payment_hash": "e62af722562573a2ca1e98545e9186060fb2b2c4c443dd46e6f158157815dc20",
            "payment_secret": "66748ba1a5adc579ed2c2c89837be215ec3472d3eb6393ec7daed1c3a3d7077c",
            "description": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
            "description_hash": None,
            "expiry": 3600,
            "min_final_cltv_expiry": 18,
            "payee": "02e1a06fb92993ee7c1824da442006c28351d947a7d832d4f189086bb2526ce3a4",
            "metadata": None,
            "features": None,
            "route_hints": [],
            "fallback": "1RustyRX2oai4EYYDpQGWvEL62BBGqN9T",
        },
    ),
    (
        "lnbc10n1pj4gtsspp5pjfvkh4dtslffmsc7dgzdf9zm7cl58vztxj4eau6kka7cv7tm76ssp53v9sf3tun5a54nha399p5jxfs2x8p6e8rch4qaqddjuhf5guulqqd950pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0puqcqzpg9qrsgqfppj3a24vwu6r8ejrss3axul8rxldph2q7z9x4f4ucfdfdqcf64xznfcpj6xpqffn4esvl48pkf473ylkc632pcs9qsn8h36z5v8a9hh5a8cvj8d2cvhlsldh0gmcmnjpkd6ux2tfsgqwt7eyp",
        {
            "currency": "bc",
            "amount_msat": 1000,
            "date": 1700015632,
            "payment_hash": "0c92cb5ead5c3e94ee18f35026a4a2dfb1fa1d8259a55cf79ab5bbec33cbdfb5",
            "payment_secret": "8b0b04c57c9d3b4acefd894a1a48c9828c70eb271e2f50740d6cb974d11ce7c0",
            "description": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
            "description_hash": None,
            "expiry": 3600,
            "min_final_cltv_expiry": 40,
            "payee": "02e1a06fb92993ee7c1824da442006c28351d947a7d832d4f189086bb2526ce3a4",
            "metadata": None,
            "features": "100000100000000",
            "route_hints": [],
            "fallback": "3EktnHQD7RiAE6uzMj2ZifT9YgRrkSgzQX",
        },
    ),
    (
        "lntb10p1pj48ax3pp5uulndwjsu9xk5q6wpnuzjaxmajq067cgwmsmaewz7kf6t560heaqsp5t89u0ak2ff4zph4q70tmh5jmzrwquukgxymgwtyrqhq4vhnp3husdpz0pu8s7rc0puzpsaudmp67cm0v3jjpc5cj5xqyz5vqcqpjmp2530gss439x9ct00ekwts9cv23nfdhghgyan8744dmu9qyysgqhw50g7f7rsqxdcqd5s4raa9ch9662j790qv72eymf2s237ytdm2jk02jzqc3u4su8lgl3tdgeskqc6d02njlvxh63dyfx6cegsym6uqq4hfvzy",
        {
            "currency": "tb",
            "amount_msat": 1,
            "date": 1700000977,
            "payment_hash": "e73f36ba50e14d6a034e0cf82974dbec80fd7b0876e1bee5c2f593a5d34fbe7a",
            "payment_secret": "59cbc7f6ca4a6a20dea0f3d7bbd25b10dc0e72c83136872c8305c1565e618df9",
            "description": "xxxxxxx ünïcode ☕",
            "description_hash": None,
            "expiry": 86400,
            "min_final_cltv_expiry": 18,
            "payee": "02e1a06fb92993ee7c1824da442006c28351d947a7d832d4f189086bb2526ce3a4",
            "metadata": "a45e8842b1298b85bdf9b39702e18a8cd2dba2e827667f56addf",
            "features": "00100100000100000000",
            "route_hints": [],
            "fallback": None,
        },
    ),
    (
        "lnbcrt100p1pj4gplxpp5pu03cvsqlax638dun4sr9ldrjsdjkj7gcuyl7u83370wp56knp0ssp5ly8e34302qlq4skczd7uz4h7jcz4eqru5urwvrw8uz4vewryzrdqhp5jjntvap52kehkw2n8852lzx45caj3ajzcu7d73l2wwr3tcpv82pqcqpj9qrsgqrzjq29e6x9vee8yqdr3d8hhd6fcdjhq7g3hvtvgauqfkz5l5u3qcd8xyq97ecqq36qqqgqqqz2yqqqqxksq958cr3rc4f3alse7nfd8np7zczd06lmnk96k6f6yvkxvfpjtvms4xyck7p5en0zf448ztwky226x428ce76sxkzjznkpf8wj2qtuv9qespvmrmk6",
        {
            "currency": "bcrt",
            "amount_msat": 10,
            "date": 1700005862,
            "payment_hash": "0f1f1c3200ff4da89dbc9d6032fda3941b2b4bc8c709ff70f18f9ee0d356985f",
            "payment_secret": "f90f98d62f503e0ac2d8137dc156fe96055c807ca706e60dc7e0aaccb86410da",
            "description": None,
            "description_hash": "94a6b6743455b37b395339e8af88d5a63b28f642c73cdf47ea738715e02c3a82",
            "expiry": 3600,
            "min_final_cltv_expiry": 18,
            "payee": "02e1a06fb92993ee7c1824da442006c28351d947a7d832d4f189086bb2526ce3a4",
            "metadata": None,
            "features": "100000100000000",
            "route_hints": [
                [
                    (
                        "028b9d18acce4e40347169ef76e9386cae0f223762d88ef009b0a9fa7220c34e62",
                        "48846x2280x2",
                        2372,
                        858,
                        45,
                    )
                ]
            ],
            "fallback": None,
        },
    ),
    (
        "lntbs1pj4gzahpp5xr763x0wslhvjumsgqc58ezyp2s3hdcfa37tt5f07xc3y5r37d0qsp5pptq7tu4dj2250t35929m2874ne4ldlec69gm8ff857mu9vakjnqdr90pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7pqcw7xasa0vdhkgefqu2vf2xqppcqpf9qyysgqr9yqfve33l8ygk8eudqnc592pya4zpl6fsmktepwnlvljq2xk05cv5ggzfzwuqqfmcqpqqqqpwgqqqqp5cqn5pykg68cp04674tqrfvg5kgpxg097nfz4pmmvgepn5ykwzjfa7fvlcfyw5qqz3cqqpsqqqtagqqqqx8qz2sr9yqgzgx8cg5pef355kks4pr7jvuxcaszc3k9u7df3mtmgrgqqs6tdjgzmyeuqqzqgqpyqqqq0gqqqqfucq85pzyphugeruzjenevgdsjq9eag2khm3m4xuy4afp9ggjjcftklsckg879gsqzhzqqyqqqqd4cqqqp3hqpvs2sgq778ugjsjxyzt7wrnkua929dxgk5l0fma4ams66zh7kt92yxy7agelyle6k3dveg4adg3zm6w5lhmkeaqty96z4zlm8m7gpwzmsspe5cvnm",
        {
            "currency": "tbs",
            "amount_msat": None,
            "date": 1700006839,
            "payment_hash": "30fda899ee87eec97370403143e4440aa11bb709ec7cb5d12ff1b1125071f35e",
            "payment_secret": "08560f2f956c94aa3d71a1545da8feacf35fb7f9c68a8d9d293d3dbe159db4a6",
            "description": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx ünïcode ☕",
            "description_hash": None,
            "expiry": 1,
            "min_final_cltv_expiry": 9,
            "payee": "02e1a06fb92993ee7c1824da442006c28351d947a7d832d4f189086bb2526ce3a4",
            "metadata": None,
            "features": "00100100000100000000",
            "route_hints": [
                [
                    (
                        "025998c7e7222c7cf1a09e2855049da883fd261bb2f2174fecfc80a359f4c32884",
                        "598647x1263x8",
                        1480,
                        211,
                        157,
                    ),
                    (
                        "024b2347c05f5d7aab00d2c452c80990f2fa691543bdb1190ce84b38524f7c967f",
                        "598952x2616x3",
                        3050,
                        199,
                        149,
                    ),
                ],
                [
                    (
                        "0204831f08a07298d296b42a11fa4ce1b1d80b11b179e6a63b5ed0340010d2db24",
                        "746703x257x9",
                        488,
                        1267,
                        61,
                    ),
                    (
                        "022206fc4647c14b33cb10d84805cf50ab5f71dd4dc257a90950894b095dbf0c59",
                        "520529x2786x8",
                        3502,
                        1591,
                        89,
                    ),
                ],
            ],
            "fallback": None,
        },
    ),
    (
        "lntbs251pj4gxhmpp5tecrugv5d580a0lzn3mv0r75y0rq8jdujf4xrn0zue9g4gcsm8pssp5m2u2murr6gag0wq9r4zpdj2ryfvmf5ypxceq8zuy6x0l0yk5ua6qdyj0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0pu8s7rc0puzpsaudmp67cm0v3jjpc5cj5xqppcqzysr9yqfh79r7cs9xt90feeel8yyv9xtltd27v70722srt3xxl5dv2pr76kpt7uyqqh2cqquqqqzfkqqqqfhcqrvp045vkgwv2rhem55aaartkjjj0xnx0hq74pnpaqjqpplppuwughegpuwvsqzpsqqrqqqq9guqqqpswqpsqr9yqtzeyc2de69tysr5mgcek9g82usxs8tykzl3q3je5ancpkw4gj87vqnw3qqqamsqquqqqrt7qqqqq5qqkspxk073r92xpy8pdm5k0mqd24qv6efks80muur0036xszedhnte8msp8hhsqrpmqqyqqqqj2cqqqpjsqpvsr9yqtk6ts3cdn44rpddtp48cw0j46sv6capzqswxtyuk6q022f99ldqcpt3y5qqk8cqq5qqqyc9qqqq87gqn5pdslug55np52ufxhf2ufwlh47n7y8ajllvhct8c87qptdszxjmknsvcqfqqp6vqqqsqqqzlcqqqpuwqp8qw8lzf6kyh78wtdpnxf87tnjyjuyan98jp6p3rxvh464m862w3vvsegk8nuy2502ttjm4p469gg4nvx3ep3jqmqlq0m5zg6ev9h993rsptujw7j",
        {
            "currency": "tbs",
            "amount_msat": 2500000000000,
            "date": 1700010747,
            "payment_hash": "5e703e21946d0efebfe29c76c78fd423c603c9bc926a61cde2e64a8aa310d9c3",
            "payment_secret": "dab8adf063d23a87b8051d4416c9432259b4d0813632038b84d19ff792d4e774",
            "description": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx "
            "ünïcode ☕",
            "description_hash": None,
            "expiry": 1,
            "min_final_cltv_expiry": 144,
            "payee": "02e1a06fb92993ee7c1824da442006c28351d947a7d832d4f189086bb2526ce3a4",
            "metadata": None,
            "features": None,
            "route_hints": [
                [
                    (
                        "026fe28fd8814cb2bd39ce7e72118532feb6abccf3fca5406b898dfa358a08fdab",
                        "360161x2987x7",
                        2358,
                        1247,
                        27,
                    ),
                    (
                        "02fad1964398a1df3ba53bde8d7694a4f34ccfb83d50cc3d048010fc21e3b88be5",
                        "123801x2096x6",
                        1351,
                        1550,
                        96,
                    ),
                ],
                [
                    (
                        "02c592614dce8ab24074da319b15075720681d64b0bf104659a76780d9d5448fe6",
                        "159368x3822x7",
                        3454,
                        80,
                        180,
                    ),
                    (
                        "026b3fd119546090e16ee967ec0d5540cd653681dfbe706f7c74680b2dbcd793ee",
                        "81391x3131x8",
                        4694,
                        1616,
                        89,
                    ),
                ],
                [
                    (
                        "02eda5c2386ceb5185ad586a7c39f2aea0cd63a11020e32c9cb680f529252fda0c",
                        "356645x2847x5",
                        4869,
                        1017,
                        157,
                    ),
                    (
                        "02d87f88a5261a2b8935d2ae25dfbd7d3f10fd97fecbe167c1fc00adb011a5bb4e",
                        "835602x1868x1",
                        766,
                        1934,
                        78,
                    ),
                ],
            ],
            "fallback": None,
        },
    ),
    (
        "lnbc1u1p5qefd7sp55l6kmcrnqz5rejy4lghmgf9de0ucmmn2s3lvkvtkrr0qkwk5r0espp5da4x63rspz5rcfretdh6573c6qlpnzpxc8yq26cyqjc4sk0srfwsdqqcqpjrzjqv3dpepm8kfdxrk3sl6wzqdf49s9c0h9ljtjrek6c08r6aejlwcnur2z3sqqrrgqqyqqqqqqqqqqfcsqjq9qxpqysgq4l5rfjd4h84w7prmtgzjvq79ddy266svuz0d7dg44jmnwjpxg0zxef6hn4j8nzfp4c67qjpe0c9aw63ghu7rtcdg6n4zka9hym69euqq8w5wmj",
        {
            "currency": "bc",
            "amount_msat": 100000,
            "date": 1745659326,
            "payment_hash": "6f6a6d447008a83c24795b6faa7a38d03e198826c1c8056b0404b15859f01a5d",
            "payment_secret": "a7f56de07300a83cc895fa2fb424adcbf98dee6a847ecb317618de0b3ad41bf3",
            "description": "",
            "description_hash": None,
            "expiry": 3600,
            "min_final_cltv_expiry": 18,
            "payee": "021294fff596e497ad2902cd5f19673e9020953d90625d68c22e91b51a45c032d3",
            "metadata": None,
            "features": "000010000000100100000100000000",
            "route_hints": [
                [
                    (
                        "0322d0e43b3d92d30ed187f4e101a9a9605c3ee5fc9721e6dac3ce3d7732fbb13e",
                        "869004x397x1",
                        0,
                        1250,
                        144,
                    )
                ]
            ],
            "fallback": None,
        },
    ),
    (
        "lnbc1u1p5qefdgsp5xj5cl559ks226f3vf3d7x2ev2qadplmkswp4649h755cfekdufsspp5sxenacdev78ssuwn5vehycs7ch2ds23hhzytut4ncm27gywtv6rqdqqcqpjrzjqdgp5ar48c8k4cns58jw9lamcdlh57trvrn9psgjrsvwz94j9tqsvrqsvcqqvqsqqqqqqqlgqqqzwyqq2q9qxpqysgqzg8e75zkcxazmd0wqmre6xgkumt7sl4ftsw0q4c6zvz8hn6zjxwz9fmdmwpupw7tw79f7gmukyeeh8vusvt03pgwfud9shj849rvrnqpgcpusw",
        {
            "currency": "bc",
            "amount_msat": 100000,
            "date": 1745659304,
            "payment_hash": "81b33ee1b9678f0871d3a33372621ec5d4d82a37b888be2eb3c6d5e411cb6686",
            "payment_secret": "34a98fd285b414ad262c4c5be32b2c503ad0ff7683835d54b7f52984e6cde261",
            "description": "",
            "description_hash": None,
            "expiry": 3600,
            "min_final_cltv_expiry": 18,
            "payee": "021294fff596e497ad2902cd5f19673e9020953d90625d68c22e91b51a45c032d3",
            "metadata": None,
            "features": "000010000000100100000100000000",
            "route_hints": [
                [
                    (
                        "03501a74753e0f6ae270a1e4e2ffbbc37f7a796360e650c1121c18e116b22ac106",
                        "790630x1538x0",
                        1000,
                        10000,
                        80,
                    )
                ]
            ],
            "fallback": None,
        },
    ),
    (
        "lnbc1u1p5qeft3sp5jn5cqclnxvucfqtjm8qnlar2vhevcuudpccv7tsuglruj3qm579spp5ygdhy0t7xu53myke8z3z024xhz4kzgk9fcqk64sp0fyeqzhmaswqdqqcqpjrzjq0euzzxv65mts5ngg8c2t3vzz2aeuevy5845jvyqulqucd8c9kkhzrtp55qq63qqqqqqqqqqqqqzwyqqyg9qxpqysgqscprcpnk8whs3askqhgu6z5a4hupyn8du2aahdcf00s5pxrs4g94sv9f95xdn4tu0wec7kfyzj439wu9z27k6m6e3q4ysjquf5agx7gp0eeye4",
        {
            "currency": "bc",
            "amount_msat": 100000,
            "date": 1745659249,
            "payment_hash": "221b723d7e37291d92d938a227aaa6b8ab6122c54e016d56017a49900afbec1c",
            "payment_secret": "94e98063f33339848172d9c13ff46a65f2cc738d0e30cf2e1c47c7c9441ba78b",
            "description": "",
            "description_hash": None,
            "expiry": 3600,
            "min_final_cltv_expiry": 18,
            "payee": "021294fff596e497ad2902cd5f19673e9020953d90625d68c22e91b51a45c032d3",
            "metadata": None,
            "features": "000010000000100100000100000000",
            "route_hints": [
                [
                    (
                        "03f3c108ccd536b8526841f0a5c58212bb9e6584a1eb493080e7c1cc34f82dad71",
                        "876965x3396x0",
                        0,
                        10000,
                        34,
                    )
                ]
            ],
            "fallback": None,
        },
    ),
    (
        "lnbc320n1pnsuamsdqqxqrrsssp5w3tlpw2zss396qh28l3a07u35zdx8nmknzryk89ackn23eywdu2spp5ckt298t835ejzh2xepyxlg57f54q27ffc2zjsjh3t5pmx4wghpcqne0vycw5dfalx5y45d2jtwqfwz437hduyccn9nxk2feay0ytxldjpf3fcjrcf5k2s56q3erj86ymlqdp703y89vt4lr4lun5z5duulcqwuwutn",
        {
            "currency": "bc",
            "amount_msat": 32000,
            "date": 1729001328,
            "payment_hash": "c596a29d678d33215d46c8486fa29e4d2a057929c285284af15d03b355c8b870",
            "payment_secret": "7457f0b94284225d02ea3fe3d7fb91a09a63cf7698864b1cbdc5a6a8e48e6f15",
            "description": "",
            "description_hash": None,
            "expiry": 3600,
            "min_final_cltv_expiry": 18,
            "payee": "02aae401c1c1665b563bab29c1bc1cc7088fd4968fc5ee90d29a32ffe57e236c43",
            "metadata": None,
            "features": None,
            "route_hints": [],
            "fallback": None,
        },
    ),
    (
        "lnbcrt620n1pn0r3vepp5zljn7g09fsyeahl4rnhuy0xax2puhua5r3gspt7ttlfrley6valqdqqcqzzsxqyz5vqsp577h763sel3q06tfnfe75kvwn5pxn344sd5vnays65f9wfgx4fpzq9qxpqysgqg3re9afz9rwwalytec04pdhf9mvh3e2k4r877tw7dr4g0fvzf9sny5nlfggdy6nduy2dytn06w50ls34qfldgsj37x0ymxam0a687mspp0ytr8",
        {
            "currency": "bcrt",
            "amount_msat": 62000,
            "date": 1727120793,
            "payment_hash": "17e53f21e54c099edff51cefc23cdd3283cbf3b41c5100afcb5fd23fe49a677e",
            "payment_secret": "f7afed4619fc40fd2d334e7d4b31d3a04d38d6b06d193e921aa24ae4a0d54844",
            "description": "",
            "description_hash": None,
            "expiry": 86400,
            "min_final_cltv_expiry": 80,
            "payee": "0252d821b4efd87bc97e081a1109d2f9af29a58775ad7ca76087b573c79e86bce1",
            "metadata": None,
            "features": "000010000000100100000100000000",
            "route_hints": [],
            "fallback": None,
        },
    ),
    (
        "lnbcrt640n1pn0r3tfpp5e30xac756gvd26cn3tgsh8ug6ct555zrvl7vsnma5cwp4g7auq5qdqqcqzzsxqyz5vqsp5xfhtzg0y3mekv6nsdnj43c346smh036t4f8gcfa2zwpxzwcryqvs9qxpqysgqw5juev8y3zxpdu0mvdrced5c6a852f9x7uh57g6fgjgcg5muqzd5474d7xgh770frazel67eejfwelnyr507q46hxqehala880rhlqspw07ta0",
        {
            "currency": "bcrt",
            "amount_msat": 64000,
            "date": 1727120745,
            "payment_hash": "cc5e6ee3d4d218d56b138ad10b9f88d6174a504367fcc84f7da61c1aa3dde028",
            "payment_secret": "326eb121e48ef3666a706ce558e235d43777c74baa4e8c27aa1382613b032019",
            "description": "",
            "description_hash": None,
            "expiry": 86400,
            "min_final_cltv_expiry": 80,
            "payee": "0252d821b4efd87bc97e081a1109d2f9af29a58775ad7ca76087b573c79e86bce1",
            "metadata": None,
            "features": "000010000000100100000100000000",
            "route_hints": [],
            "fallback": None,
        },
    ),
]


@pytest.mark.parametrize("invoice,expected", CASES)
def test_decode_matches_bitstring_3(invoice, expected):
    assert fields(invoice) == expected


def test_decode_still_rejects_a_bad_checksum():
    with pytest.raises(Bolt11Bech32InvalidException):
        bolt11.decode(
            "lnbc10u1pjap7phpp50s9lzr3477j0tvacpfy2ucrs4q0q6cvn232ex7nt2zqxxxj8gxrsdpv2phhwetjv4jzqcneypqyc6t8dp6xu6twva2xjuzzda6qcqzzsxqrrsss"
        )
