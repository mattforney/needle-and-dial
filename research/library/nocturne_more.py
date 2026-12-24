# SPDX-License-Identifier: MPL-2.0
"""Nocturne's second round (Matt's picks of 5 Dec 2026 in the doc "More music for Nocturne and Free Form", every row
marked Add): the works the picked uploads hold, each a program of its own, for research/library/build.py's nocturne
part. Each work names its upload (i), as Nocturne's first works all came from one.

    works()     every work, in the order the doc lists its upload
    christmas() the works the Christmas programming plays too (catalog/holiday.json's nocturne)

The doc marked the sacred works Christmas only, by Matt's rule for the Gramophone. Matt's call of 5 Dec: they play all
year as well, and in the Christmas programming. Of them, the Christmas programming takes those of the season (Advent,
Christmas and the New Year: the chorales on its hymns, Bach's Magnificat), not a requiem or the Passion and Easter
chorales. A Christmas hymn that wasn't marked (Joy to the World, in a Handel concert) plays only at Christmas, by his rule.

A work plays only if it was published in 1930 or earlier (the US public-domain line in 2026); the concerts' later works
stay off (published_by_1930). An upload's second copy of a recording plays once: Kibbie's two files of BWV 545's fugue,
S D Rodrian's ALT takes of the nocturnes, the Handel concert's whole-concert file beside its tracks, and OnClassical's
"part 1" of Schumann's Album for the Young, which holds part 2's files (its part 2 upload plays).
"""
import gzip
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = ('classicalmore', 'nocturnesources', 'classical')


def _load():
    items = {}
    for name in SOURCES:
        with gzip.open(os.path.join(HERE, name + '.json.gz'), 'rt', encoding='utf-8') as f:
            for i, it in json.load(f)['items'].items():
                items.setdefault(i, it)
    return items


def _work(i, c, n, p, tracks):
    """A catalog work: its upload, composer, name, performer and tracks (file|seconds|movement)."""
    return {'i': i, 'c': c, 'n': n, 'p': p, 't': [f"{f}|{round(s)}|{t.replace('|', '/')}" for f, s, t in tracks]}


BACH = 'Johann Sebastian Bach'
ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']

# ---- James Kibbie's Bach organ works (BachOrganWorksByJamesKibbie, CC BY-NC-ND 3.0) ------------------------------
# The files are named for their BWV numbers alone (BWV0525i.mp3: the sonata's first movement).
KIBBIE = 'BachOrganWorksByJamesKibbie'
FREE = {
    525: ('Trio Sonata No. 1 in E-flat major', ['I.', 'II. Adagio', 'III. Allegro']),
    526: ('Trio Sonata No. 2 in C minor', ['I. Vivace', 'II. Largo', 'III. Allegro']),
    527: ('Trio Sonata No. 3 in D minor', ['I. Andante', 'II. Adagio e dolce', 'III. Vivace']),
    528: ('Trio Sonata No. 4 in E minor', ['I. Adagio – Vivace', 'II. Andante', "III. Un poc' allegro"]),
    529: ('Trio Sonata No. 5 in C major', ['I. Allegro', 'II. Largo', 'III. Allegro']),
    530: ('Trio Sonata No. 6 in G major', ['I. Vivace', 'II. Lente', 'III. Allegro']),
    531: ('Prelude and Fugue in C major', None), 532: ('Prelude and Fugue in D major', None),
    533: ('Prelude and Fugue in E minor', None), 534: ('Prelude and Fugue in F minor', None),
    535: ('Prelude and Fugue in G minor', None), 536: ('Prelude and Fugue in A major', None),
    537: ('Fantasia and Fugue in C minor', ['Fantasia and Fugue']), 538: ('Toccata and Fugue in D minor, "Dorian"', ['Toccata', 'Fugue']),
    539: ('Prelude and Fugue in D minor', None), 540: ('Toccata and Fugue in F major', ['Toccata', 'Fugue']),
    541: ('Prelude and Fugue in G major', None), 542: ('Fantasia and Fugue in G minor', ['Fantasia', 'Fugue']),
    543: ('Prelude and Fugue in A minor', None), 544: ('Prelude and Fugue in B minor', None),
    545: ('Prelude and Fugue in C major', None), 546: ('Prelude and Fugue in C minor', None),
    547: ('Prelude and Fugue in C major', None), 548: ('Prelude and Fugue in E minor, "Wedge"', None),
    549: ('Prelude and Fugue in C minor', None), 550: ('Prelude and Fugue in G major', ['Prelude and Fugue']),
    551: ('Prelude and Fugue in A minor', ['Prelude and Fugue']), 552: ('Prelude and Fugue in E-flat major, "St. Anne"', None),
    562: ('Fantasia and Fugue in C minor', ['Fantasia', 'Fugue']), 563: ('Fantasia in B minor', ['Fantasia']),
    564: ('Toccata, Adagio and Fugue in C major', ['Toccata', 'Adagio', 'Fugue']), 565: ('Toccata and Fugue in D minor', ['Toccata and Fugue']),
    566: ('Toccata in E major', ['Toccata']), 568: ('Prelude in G major', ['Prelude']), 569: ('Prelude in A minor', ['Prelude']),
    570: ('Fantasia in C major', ['Fantasia']), 571: ('Fantasia in G major', ['Fantasia']),
    572: ('Fantasia in G major, "Pièce d\'orgue"', ['Pièce d\'orgue']), 573: ('Fantasia in C major (a fragment)', ['Fantasia']),
    574: ('Fugue in C minor, on a theme by Legrenzi', ['Fugue']), 575: ('Fugue in C minor', ['Fugue']),
    577: ('Fugue in G major, "Gigue"', ['Fugue']), 578: ('Fugue in G minor, "Little"', ['Fugue']),
    579: ('Fugue in B minor, on a theme by Corelli', ['Fugue']), 582: ('Passacaglia and Fugue in C minor', ['Passacaglia and Fugue']),
    583: ('Trio in D minor', ['Trio']), 585: ('Trio in C minor', ['Trio']), 586: ('Trio in G major', ['Trio']),
    587: ('Aria in F major', ['Aria']), 588: ('Canzona in D minor', ['Canzona']), 589: ('Alla breve in D major', ['Alla breve']),
    590: ('Pastorale in F major', ['I.', 'II.', 'III. Aria', 'IV.']), 591: ('Little Harmonic Labyrinth', ['Kleines harmonisches Labyrinth']),
    592: ('Concerto in G major, after Prince Johann Ernst of Saxe-Weimar', ['I.', 'II. Grave', 'III. Presto']),
    593: ('Concerto in A minor, after Vivaldi', ['I.', 'II. Adagio', 'III. Allegro']),
    594: ('Concerto in C major, after Vivaldi', ['I.', 'II. Recitativo: Adagio', 'III. Allegro']),
    595: ('Concerto in C major, after Prince Johann Ernst of Saxe-Weimar', ['Concerto']),
    596: ('Concerto in D minor, after Vivaldi', ['I.', 'II. Fuga', 'III. Largo e spiccato', 'IV.']),
    598: ('Pedal Exercise in G minor', ['Pedal-Exercitium']),
    802: ('Duetto No. 1 in E minor', ['Duetto']), 803: ('Duetto No. 2 in F major', ['Duetto']),
    804: ('Duetto No. 3 in G major', ['Duetto']), 805: ('Duetto No. 4 in A minor', ['Duetto']),
}
CHORALES = {
    599: 'Nun komm, der Heiden Heiland', 600: 'Gott, durch deine Güte', 601: "Herr Christ, der ein'ge Gottes-Sohn",
    602: 'Lob sei dem allmächtigen Gott', 603: 'Puer natus in Bethlehem', 604: 'Gelobet seist du, Jesu Christ',
    605: 'Der Tag, der ist so freudenreich', 606: 'Vom Himmel hoch, da komm ich her', 607: 'Vom Himmel kam der Engel Schar',
    608: 'In dulci jubilo', 609: 'Lobt Gott, ihr Christen, allzugleich', 610: 'Jesu, meine Freude',
    611: 'Christum wir sollen loben schon', 612: "Wir Christenleut'", 613: 'Helft mir Gottes Güte preisen',
    614: 'Das alte Jahr vergangen ist', 615: 'In dir ist Freude', 616: 'Mit Fried und Freud ich fahr dahin',
    617: 'Herr Gott, nun schleuß den Himmel auf', 618: 'O Lamm Gottes, unschuldig', 619: 'Christe, du Lamm Gottes',
    620: 'Christus, der uns selig macht', 621: 'Da Jesus an dem Kreuze stund', 622: 'O Mensch, bewein dein Sünde groß',
    623: 'Wir danken dir, Herr Jesu Christ, daß du für uns gestorben bist', 624: "Hilf Gott, daß mir's gelinge",
    625: 'Christ lag in Todesbanden', 626: 'Jesus Christus, unser Heiland, der den Tod überwand', 627: 'Christ ist erstanden',
    628: "Erstanden ist der heil'ge Christ", 629: 'Erschienen ist der herrliche Tag', 630: 'Heut triumphieret Gottes Sohn',
    631: 'Komm, Gott Schöpfer, Heiliger Geist', 632: 'Herr Jesu Christ, dich zu uns wend', 633: 'Liebster Jesu, wir sind hier',
    635: "Dies sind die heil'gen zehn Gebot", 636: 'Vater unser im Himmelreich', 637: 'Durch Adams Fall ist ganz verderbt',
    638: 'Es ist das Heil uns kommen her', 639: 'Ich ruf zu dir, Herr Jesu Christ', 640: 'In dich hab ich gehoffet, Herr',
    641: 'Wenn wir in höchsten Nöten sein', 642: 'Wer nur den lieben Gott läßt walten', 643: 'Alle Menschen müssen sterben',
    644: 'Ach wie nichtig, ach wie flüchtig',
    645: 'Wachet auf, ruft uns die Stimme', 646: 'Wo soll ich fliehen hin', 647: 'Wer nur den lieben Gott läßt walten',
    648: 'Meine Seele erhebt den Herren', 649: 'Ach bleib bei uns, Herr Jesu Christ', 650: 'Kommst du nun, Jesu, vom Himmel herunter',
    651: 'Fantasia super Komm, Heiliger Geist', 652: 'Komm, Heiliger Geist', 653: 'An Wasserflüssen Babylon',
    654: 'Schmücke dich, o liebe Seele', 655: 'Trio super Herr Jesu Christ, dich zu uns wend', 656: 'O Lamm Gottes, unschuldig',
    657: 'Nun danket alle Gott', 658: 'Von Gott will ich nicht lassen', 659: 'Nun komm, der Heiden Heiland',
    660: 'Trio super Nun komm, der Heiden Heiland', 661: 'Nun komm, der Heiden Heiland, in organo pleno',
    662: 'Allein Gott in der Höh sei Ehr', 663: 'Allein Gott in der Höh sei Ehr', 664: 'Trio super Allein Gott in der Höh sei Ehr',
    665: 'Jesus Christus, unser Heiland', 666: 'Jesus Christus, unser Heiland, alio modo', 667: 'Komm, Gott Schöpfer, Heiliger Geist',
    668: 'Vor deinen Thron tret ich hiermit',
    669: 'Kyrie, Gott Vater in Ewigkeit', 670: 'Christe, aller Welt Trost', 671: 'Kyrie, Gott heiliger Geist',
    672: 'Kyrie, Gott Vater in Ewigkeit, manualiter', 673: 'Christe, aller Welt Trost, manualiter',
    674: 'Kyrie, Gott heiliger Geist, manualiter', 675: 'Allein Gott in der Höh sei Ehr', 676: 'Allein Gott in der Höh sei Ehr',
    677: 'Fughetta super Allein Gott in der Höh sei Ehr', 678: "Dies sind die heil'gen zehn Gebot",
    679: "Fughetta super Dies sind die heil'gen zehn Gebot", 680: 'Wir glauben all an einen Gott',
    681: 'Fughetta super Wir glauben all an einen Gott', 682: 'Vater unser im Himmelreich',
    683: 'Vater unser im Himmelreich, manualiter', 684: 'Christ, unser Herr, zum Jordan kam',
    685: 'Christ, unser Herr, zum Jordan kam, manualiter', 686: 'Aus tiefer Not schrei ich zu dir',
    687: 'Aus tiefer Not schrei ich zu dir, manualiter', 688: 'Jesus Christus, unser Heiland',
    689: 'Fuga super Jesus Christus, unser Heiland',
    690: 'Wer nur den lieben Gott läßt walten', 691: 'Wer nur den lieben Gott läßt walten', 694: 'Wo soll ich fliehen hin',
    695: 'Fantasia super Christ lag in Todesbanden', 696: 'Christum wir sollen loben schon', 697: 'Gelobet seist du, Jesu Christ',
    698: 'Herr Christ, der einig Gottes Sohn', 699: 'Nun komm, der Heiden Heiland', 700: 'Vom Himmel hoch, da komm ich her',
    701: 'Vom Himmel hoch, da komm ich her', 702: 'Das Jesulein soll doch mein Trost', 703: 'Gottes Sohn ist kommen',
    704: 'Lob sei dem allmächtigen Gott', 705: 'Durch Adams Fall ist ganz verderbt', 706: 'Liebster Jesu, wir sind hier',
    707: 'Ich hab mein Sach Gott heimgestellt', 708: 'Ich hab mein Sach Gott heimgestellt', 709: 'Herr Jesu Christ, dich zu uns wend',
    710: 'Wir Christenleut habn jetzund Freud', 711: 'Allein Gott in der Höh sei Ehr', 712: 'In dich hab ich gehoffet, Herr',
    713: 'Fantasia super Jesu, meine Freude',
    714: 'Ach Gott und Herr', 715: 'Allein Gott in der Höh sei Ehr', 716: 'Fuga super Allein Gott in der Höh sei Ehr',
    717: 'Allein Gott in der Höh sei Ehr', 718: 'Christ lag in Todesbanden', 719: 'Der Tag, der ist so freudenreich',
    720: 'Ein feste Burg ist unser Gott', 721: 'Erbarm dich mein, o Herre Gott', 722: 'Gelobet seist du, Jesu Christ',
    724: 'Gott, durch deine Güte', 725: 'Herr Gott, dich loben wir', 726: 'Herr Jesu Christ, dich zu uns wend',
    727: 'Herzlich tut mich verlangen', 728: 'Jesus, meine Zuversicht', 729: 'In dulci jubilo', 730: 'Liebster Jesu, wir sind hier',
    731: 'Liebster Jesu, wir sind hier', 732: 'Lobt Gott, ihr Christen, allzugleich', 733: 'Fuga sopra il Magnificat',
    734: 'Nun freut euch, lieben Christen g\'mein', 735: 'Valet will ich dir geben', 736: 'Valet will ich dir geben',
    737: 'Vater unser im Himmelreich', 738: 'Vom Himmel hoch, da komm ich her', 739: 'Wie schön leucht\' uns der Morgenstern',
    741: 'Ach Gott, vom Himmel sieh darein', 742: 'Ach Herr, mich armen Sünder', 743: 'Ach, was ist doch unser Leben',
    747: 'Christus, der uns selig macht', 749: 'Herr Jesu Christ, dich zu uns wend', 750: 'Herr Jesu Christ, meins Lebens Licht',
    752: 'Jesu, der du meine Seele', 753: 'Jesu, meine Freude', 754: 'Liebster Jesu, wir sind hier',
    755: 'Nun freut euch, lieben Christen', 756: 'Nun ruhen alle Wälder', 757: 'O Herre Gott, dein göttlich Wort',
    758: 'O Vater, allmächtiger Gott', 762: 'Vater unser im Himmelreich', 763: 'Wie schön leuchtet der Morgenstern',
    764: 'Wie schön leuchtet der Morgenstern', 765: 'Wir glauben all an einen Gott',
    1090: "Wir Christenleut'", 1091: 'Das alte Jahr vergangen ist', 1092: 'Herr Gott, nun schleuß den Himmel auf',
    1093: 'Herzliebster Jesu, was hast du verbrochen', 1094: 'O Jesu, wie ist dein Gestalt', 1095: 'O Lamm Gottes, unschuldig',
    1097: 'Ehre sei dir, Christe, der du leidest Not', 1098: 'Wir glauben all an einen Gott', 1099: 'Aus tiefer Not schrei ich zu dir',
    1100: 'Allein zu dir, Herr Jesu Christ', 1101: 'Durch Adams Fall ist ganz verderbt', 1102: 'Du Friedefürst, Herr Jesu Christ',
    1103: 'Erhalt uns, Herr, bei deinem Wort', 1104: 'Wenn dich Unglück tut greifen an', 1105: 'Jesu, meine Freude',
    1106: 'Gott ist mein Heil, mein Hilf und Trost', 1107: 'Jesu, meines Lebens Leben', 1108: 'Als Jesus Christus in der Nacht',
    1109: 'Ach Gott, tu dich erbarmen', 1110: 'O Herre Gott, dein göttlich Wort', 1111: 'Nun lasset uns den Leib begraben',
    1112: 'Christus, der ist mein Leben', 1113: 'Ich hab mein Sach Gott heimgestellt', 1114: 'Herr Jesu Christ, du höchstes Gut',
    1115: 'Herzlich lieb hab ich dich, o Herr', 1116: 'Was Gott tut, das ist wohlgetan', 1117: 'Alle Menschen müssen sterben',
    1118: 'Werde munter, mein Gemüte', 1119: 'Wie nach einer Wasserquelle', 1120: 'Christ, der du bist der helle Tag',
}
# The chorales, a program a collection or part of one, each with the BWV numbers it holds; True: the Christmas
# programming's too.
CHORALE_GROUPS = [
    ('Orgelbüchlein: the Advent chorales, BWV 599–602', range(599, 603), True),
    ('Orgelbüchlein: the Christmas chorales, BWV 603–612', range(603, 613), True),
    ('Orgelbüchlein: the New Year chorales, BWV 613–615', range(613, 616), True),
    ('Orgelbüchlein: Candlemas and Passiontide, BWV 616–624', range(616, 625), False),
    ('Orgelbüchlein: Easter and Whitsun, BWV 625–633', range(625, 634), False),
    ('Orgelbüchlein: the catechism and the Christian life, BWV 635–644', range(635, 645), False),
    ('Schübler Chorales, BWV 645–650', range(645, 651), False),
    ('Leipzig Chorales, BWV 651–655', range(651, 656), False),
    ('Leipzig Chorales, BWV 656–658', range(656, 659), False),
    ('Leipzig Chorales: Nun komm, der Heiden Heiland, BWV 659–661', range(659, 662), True),
    ('Leipzig Chorales, BWV 662–668', range(662, 669), False),
    ('Clavier-Übung III: the Kyrie and Christe settings, BWV 669–674', range(669, 675), False),
    ('Clavier-Übung III: chorales, BWV 675–681', range(675, 682), False),
    ('Clavier-Übung III: chorales, BWV 682–689', range(682, 690), False),
    ('Kirnberger Chorales, BWV 690–695', range(690, 696), False),
    ('Kirnberger Chorales: the Advent and Christmas fughettas, BWV 696–704', range(696, 705), True),
    ('Kirnberger Chorales, BWV 705–713', range(705, 714), False),
    ('Chorales for Christmas, BWV 719–738', (719, 722, 724, 729, 732, 738), True),
    ('Chorale preludes, BWV 714–721', (714, 715, 716, 717, 718, 720, 721), False),
    ('Chorale preludes, BWV 725–737', (725, 726, 727, 728, 730, 731, 733, 734, 735, 736, 737), False),
    ('Chorale preludes, BWV 739–765', range(739, 766), False),
    ('Partita on "Christ, der du bist der helle Tag", BWV 766', (766,), False),
    ('Partita on "O Gott, du frommer Gott", BWV 767', (767,), False),
    ('Partita on "Sei gegrüßet, Jesu gütig", BWV 768', (768,), False),
    ('Canonic Variations on "Vom Himmel hoch, da komm ich her", BWV 769a', (769,), True),
    ('Partita on "Ach, was soll ich Sünder machen", BWV 770', (770,), False),
    ('Neumeister Chorales: Christmas and the New Year, BWV 1090–1092', range(1090, 1093), True),
    ('Neumeister Chorales, BWV 1093–1105', range(1093, 1106), False),
    ('Neumeister Chorales, BWV 1106–1120', range(1106, 1121), False),
]
# The rest of the upload, the doc's chorale row took it too: late finds and works whose authorship is in doubt, under
# their catalogue numbers.
KIBBIE_OTHER = [
    ('Late finds: BWV 957, 1085, 1121 and 1128', ['BWV0957.mp3', 'BWV1085.mp3', 'BWV1121.mp3', 'BWV1128.mp3'],
     ['Machs mit mir, Gott, nach deiner Güt, BWV 957', 'O Lamm Gottes, unschuldig, BWV 1085', 'Fantasia in C minor, BWV 1121',
      'Wo Gott, der Herr, nicht bei uns hält, BWV 1128']),
    ('Works of doubtful authorship: BWV 131a, Anh. 42–200 and the Emans collection',
     ['BWV0131a.mp3', 'Anh042.mp3', 'Anh049.mp3', 'Anh050.mp3', 'Anh058.mp3', 'Anh075.mp3', 'Anh078.mp3', 'Anh200.mp3',
      'Emans019.mp3', 'Emans053.mp3', 'Emans069.mp3', 'Emans100.mp3', 'Emans101.mp3'],
     ['Fugue in G minor, BWV 131a', 'BWV Anh. 42', 'BWV Anh. 49', 'BWV Anh. 50', 'BWV Anh. 58',
      "Herr Christ, der einig Gottes Sohn, BWV Anh. 75", 'BWV Anh. 78', 'BWV Anh. 200', 'Emans 19', 'Emans 53', 'Emans 69',
      'Emans 100', 'Emans 101']),
]
SAME_FILE = {(KIBBIE, 'BWV545ii.mp3')}  # a second copy of BWV0545ii.mp3, its fugue


def kibbie(items):
    """(works, the Christmas programming's)."""
    tracks = {f: s for f, s, *_ in items[KIBBIE]['tracks'] if (KIBBIE, f) not in SAME_FILE}
    by = {}
    for f in sorted(tracks):
        m = re.fullmatch(r'BWV0*(\d+)(a?)(i{1,3}|iv|v|_[12])?\.mp3', f)
        if m and m.group(2) != 'a' or (m and m.group(1) == '769'):
            by.setdefault(int(m.group(1)), []).append(f)
    used, works, xmas = set(), [], []
    for n, (name, mvts) in FREE.items():
        fs = by.get(n)
        if not fs:
            raise SystemExit(f'Kibbie: no files for BWV {n}')
        mvts = mvts or ['Prelude', 'Fugue']
        if len(mvts) != len(fs):
            raise SystemExit(f'Kibbie: BWV {n} has {len(fs)} files, {len(mvts)} movements named')
        works.append(_work(KIBBIE, BACH, f'{name}, BWV {n}', 'James Kibbie', [(f, tracks[f], t) for f, t in zip(fs, mvts, strict=True)]))
        used.update(fs)
    for name, nums, season in CHORALE_GROUPS:
        tr = []
        for n in nums:
            for k, f in enumerate(by.get(n, [])):
                if n == 769:
                    title = f'Variation {k + 1}'
                elif n in (766, 767, 768, 770):
                    title = 'The partita'
                else:
                    title = f'{CHORALES[n]}, BWV {n}'
                tr.append((f, tracks[f], title))
                used.add(f)
        if not tr:
            raise SystemExit(f'Kibbie: nothing in {name}')
        w = _work(KIBBIE, BACH, name, 'James Kibbie', tr)
        works.append(w)
        if season:
            xmas.append(w)
    for name, fs, titles in KIBBIE_OTHER:
        works.append(_work(KIBBIE, BACH, name, 'James Kibbie', [(f, tracks[f], t) for f, t in zip(fs, titles, strict=True)]))
        used.update(fs)
    left = sorted(set(tracks) - used)
    if left:
        raise SystemExit(f'Kibbie: files no work holds: {left}')
    return works, xmas


def natural(s):
    return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', s.lower())]


def tracks_of(items, i, rx=None, key=None, skip=None):
    """An upload's tracks (file, seconds, its title), those whose file matches rx, in natural order or key's."""
    out = [(f, s, t or '') for f, s, t, *_ in items[i]['tracks'] if (rx is None or re.search(rx, f)) and not (skip and re.search(skip, f))]
    return sorted(out, key=key or (lambda x: natural(x[0])))


def named(tr, titles):
    if len(tr) != len(titles):
        raise SystemExit(f'{len(tr)} tracks, {len(titles)} titles: {[x[0] for x in tr]}')
    return [(f, s, t) for (f, s, _), t in zip(tr, titles, strict=True)]


# ---- Kimiko Ishizaka (CC0 and the public domain mark) ----------------------------------------------------------------
def ishizaka(items):
    wtc, out = 'bach-well-tempered-clavier-book-1', []
    tr = tracks_of(items, wtc)
    half = lambda a, b: [(f, s, t) for f, s, t in tr if a <= int(re.search(r'No\. (\d+)', t).group(1)) <= b]  # noqa: E731
    out.append(_work(wtc, BACH, 'The Well-Tempered Clavier, Book 1: Nos. 1–12, BWV 846–857', 'Kimiko Ishizaka', half(1, 12)))
    out.append(_work(wtc, BACH, 'The Well-Tempered Clavier, Book 1: Nos. 13–24, BWV 858–869', 'Kimiko Ishizaka', half(13, 24)))
    aof = 'pandacd-715-js-bach-the-art-of-the-fugue-kunst-der-fuge-bwv-1080'
    tr = [(f, s, re.sub(r'\bA([34])\b', r'a \1', t).replace('Fuga a3 Soggetti (completion by Pianist)', 'Fuga a 3 soggetti, completed by Kimiko Ishizaka'))
          for f, s, t in tracks_of(items, aof)]
    out.append(_work(aof, BACH, 'The Art of Fugue, BWV 1080', 'Kimiko Ishizaka', tr))
    # The Open Goldberg in its complete upload: the one the doc linked (OpenGoldbergVariations) lacks a variation.
    gold = 'The_Open_Goldberg_Variations-11823'
    out.append(_work(gold, BACH, 'Goldberg Variations, BWV 988', 'Kimiko Ishizaka', tracks_of(items, gold)))
    return out


# ---- OnClassical (Creative Commons BY-SA 3.0 and BY-NC-SA 3.0) --------------------------------------------------------
def onclassical(items):
    out = []
    w = lambda i, c, n, p, tr: out.append(_work(i, c, n, p, tr))  # noqa: E731
    tr = tracks_of(items, 'AOC25B', key=lambda x: int(re.search(r'fugue_(\d+)-i_', x[0]).group(1)))
    w('AOC25B', BACH, 'The Art of Fugue, BWV 1080: Contrapuncti 1–10', 'Antonio Palareti', named(tr, [f'Contrapunctus {n}' for n in range(1, 11)]))
    w('AOC26B', BACH, 'The Art of Fugue, BWV 1080: Contrapuncti 12 and 13, and the canons', 'Antonio Palareti',
      named(tracks_of(items, 'AOC26B'), ['Contrapunctus 12, rectus', 'Contrapunctus 12, inversus', 'Contrapunctus 13, inversus',
                                         'Contrapunctus 13, rectus', 'Canon in hypodiapason', 'Canon alla decima', 'Canon alla duodecima',
                                         'Canon per augmentationem in contrario motu']))
    i = 'onclassical-OC9CR'
    w(i, 'Ludwig van Beethoven', 'Piano Sonata No. 30 in E major, Op. 109', 'Marco Tezza',
      named(tracks_of(items, i, r'beethoven'), ['I. Vivace, ma non troppo – Adagio espressivo', 'II. Prestissimo', 'III. Andante molto cantabile ed espressivo']))
    w(i, 'Johannes Brahms', 'Piano Sonata No. 3 in F minor, Op. 5', 'Marco Tezza',
      named(tracks_of(items, i, r'brahms'), ['I. Allegro maestoso', 'II. Andante espressivo', 'III. Scherzo: Allegro energico',
                                             'IV. Intermezzo: Andante molto', 'V. Finale: Allegro moderato ma rubato']))
    i = 'AOC17V'
    ROM = {r: n for n, r in enumerate('I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII XXIII XXIV XXV'.split(), 1)}

    def var_key(x):
        m = re.search(r'Var\. ([IVX]+)', x[2])
        return 0 if 'Aria' in x[2] else 99 if 'Fuga' in x[2] else ROM[m.group(1)]

    def var_title(t):
        m = re.search(r'Var\. ([IVX]+)(?:-([IVX]+))?', t)
        return 'Aria' if 'Aria' in t else 'Fugue' if 'Fuga' in t else (f'Variations {m.group(1)}–{m.group(2)}' if m.group(2) else f'Variation {m.group(1)}')
    tr = tracks_of(items, i, r'haendel', key=var_key)
    w(i, 'Johannes Brahms', 'Variations and Fugue on a Theme by Handel, Op. 24', 'Pierre Feraux', [(f, s, var_title(t)) for f, s, t in tr])
    w(i, 'Joseph Haydn', 'Piano Sonata in G major, Hob. XVI:40', 'Pierre Feraux', named(tracks_of(items, i, r'haydn'), ['I. Allegretto innocente', 'II. Presto']))
    w(i, 'Franz Liszt', 'Piano Sonata in B minor, S. 178', 'Pierre Feraux',
      named(tracks_of(items, i, r'liszt'), ['Lento assai – Allegro energico', 'Recitativo – Andante sostenuto', 'Allegro energico']))
    i, p, c = 'AOC31LR', 'Jacopo Salvatori', 'Claude Debussy'
    w(i, c, 'Images, Book 1, L. 110', p, named(tracks_of(items, i, r'images_i_\d'), ["Reflets dans l'eau", 'Hommage à Rameau', 'Mouvement']))
    w(i, c, 'Images, Book 2, L. 111', p, named(tracks_of(items, i, r'images_ii_\d'), ['Cloches à travers les feuilles', 'Et la lune descend sur le temple qui fut', "Poissons d'or"]))
    w(i, c, 'Suite bergamasque, L. 75', p, named(tracks_of(items, i, r'_suite_'), ['Prélude', 'Menuet', 'Clair de lune', 'Passepied']))
    w(i, c, "L'Isle joyeuse, L. 106", p, named(tracks_of(items, i, r'isle'), ["L'Isle joyeuse"]))
    i = 'AOC5LR'
    tr = tracks_of(items, i, key=lambda x: int(re.search(r'_(\d+)\.mp3$', x[0]).group(1)))
    w(i, 'Ferruccio Busoni', '24 Preludes, Op. 37', 'Daniele Petralia',
      [(f, s, f"{n}. {re.search(r'Busoni: (.+?) from', t).group(1)}") for n, (f, s, t) in enumerate(tr, 1)])
    w('AOC24R', 'Franz Liszt', 'Années de pèlerinage, deuxième année: Italie, S. 161', 'Roberto Poli',
      named(tracks_of(items, 'AOC24R'), ['Sposalizio', 'Il penseroso', 'Canzonetta del Salvator Rosa', 'Sonetto 47 del Petrarca',
                                         'Sonetto 104 del Petrarca', 'Sonetto 123 del Petrarca', 'Après une lecture du Dante: Fantasia quasi sonata']))
    i = 'AOC1R'
    KEYS = ['C major', 'A minor', 'G major', 'E minor', 'D major', 'B minor', 'A major', 'F-sharp minor', 'E major', 'C-sharp minor', 'B major',
            'G-sharp minor', 'F-sharp major', 'E-flat minor', 'D-flat major', 'B-flat minor', 'A-flat major', 'F minor', 'E-flat major', 'C minor',
            'B-flat major', 'G minor', 'F major', 'D minor']
    tr = tracks_of(items, i, r'preludes', key=lambda x: int(re.search(r'_(\d+)\.mp3$', x[0]).group(1)))
    w(i, 'Frédéric Chopin', '24 Preludes, Op. 28', 'Giampaolo Stuani',
      [(f, s, f"No. {n} in {KEYS[n - 1]}: {re.search(r'Chopin: (.+?) from', t).group(1)}") for n, (f, s, t) in enumerate(tr, 1)])
    w(i, 'Maurice Ravel', 'La Valse, for piano', 'Giampaolo Stuani', named(tracks_of(items, i, r'la_valse'), ['La Valse']))
    i = 'AOC13R'
    w(i, 'Frédéric Chopin', 'The four Scherzos', 'Gianluca Luisi',
      named(tracks_of(items, i, r'scherzo'), ['Scherzo No. 1 in B minor, Op. 20', 'Scherzo No. 2 in B-flat minor, Op. 31',
                                              'Scherzo No. 3 in C-sharp minor, Op. 39', 'Scherzo No. 4 in E major, Op. 54']))
    w(i, 'Frédéric Chopin', 'Polonaise in A-flat major, Op. 53, "Heroic"', 'Gianluca Luisi', named(tracks_of(items, i, r'polonaise'), ['Polonaise']))
    SUITES = {1: 'A major, HWV 426', 2: 'F major, HWV 427', 3: 'D minor, HWV 428', 4: 'E minor, HWV 429', 5: 'E major, HWV 430',
              6: 'F-sharp minor, HWV 431', 7: 'G minor, HWV 432', 8: 'F minor, HWV 433'}
    for i in ('AOC33B', 'AOC34B'):
        for n in sorted({int(re.search(r'suites_(\d)_', f).group(1)) for f, *_ in items[i]['tracks']}):
            tr = tracks_of(items, i, rf'suites_{n}_')
            w(i, 'George Frideric Handel', f'Keyboard Suite No. {n} in {SUITES[n]}', 'Simone Stella',
              [(f, s, re.search(r' - (.+?) from Suite', t).group(1).replace('Air + Double I-V', 'Air and five doubles').replace('Air, Double 1-5', 'Air and five doubles'))
               for f, s, t in tr])
    i = 'AOC20R'
    w(i, 'Johannes Brahms', 'String Quintet No. 1 in F major, Op. 88', 'Ensemble Materassi',
      named(tracks_of(items, i, r'quintet_1_'), ['I. Allegro non troppo ma con brio', 'II. Grave ed appassionato – Allegretto vivace', 'III. Allegro energico']))
    w(i, 'Johannes Brahms', 'String Quintet No. 2 in G major, Op. 111', 'Ensemble Materassi',
      named(tracks_of(items, i, r'quintet_2_'), ['I. Allegro non troppo, ma con brio', 'II. Adagio', 'III. Un poco allegretto', 'IV. Vivace ma non troppo presto']))
    i, c, p = 'AOC7Cs-twin_904', 'Wolfgang Amadeus Mozart', 'Gianluca Luisi'
    w(i, c, 'Fantasia in C minor, K. 475, and Piano Sonata in C minor, K. 457', p,
      named(tracks_of(items, i, r'_475_') + tracks_of(items, i, r'_457_'), ['Fantasia', 'Sonata: I. Molto allegro', 'Sonata: II. Adagio', 'Sonata: III. Allegro assai']))
    w(i, c, 'Piano Sonata in C major, K. 330', p, named(tracks_of(items, i, r'_330_'), ['I. Allegro moderato', 'II. Andante cantabile', 'III. Allegretto']))
    w(i, c, 'Piano Sonata in D major, K. 576', p, named(tracks_of(items, i, r'_576_'), ['I. Allegro', 'II. Adagio', 'III. Allegretto']))
    i = 'AOC3R'  # its twin AOC2R, "part 1", holds the same files
    tr = tracks_of(items, i, key=lambda x: natural(re.search(r'68-ii_([\d-]+)\.mp3', x[0]).group(1)))
    w(i, 'Robert Schumann', 'Album for the Young, Op. 68, Part 2', 'Marco Tezza',
      [(f, s, re.search(r'Schumann: (.+?) from Die Album', t).group(1).replace('Geburtstalbum fuer', 'Geburtstagsalbum für').replace('Frouhliche', 'Fröhliche')
        .replace('Laendliches', 'Ländliches').replace('Reiterstueck', 'Reiterstück').replace('Nachklaenge', 'Nachklänge')) for f, s, t in tr])
    return out


# ---- Single recordings and smaller sets ------------------------------------------------------------------------------
CHOPIN_OPUS = [  # S D Rodrian's nocturnes (his numbering, the order of an old complete edition), a program an opus
    ('Nocturnes, Op. 9', (3, 4, 5)), ('Nocturnes, Op. 15', (6, 7, 8)), ('Nocturnes, Op. 27', (9, 10)), ('Nocturnes, Op. 32', (11, 12)),
    ('Nocturnes, Op. 37', (14, 15)), ('Nocturnes, Op. 48', (16, 17)), ('Nocturnes, Op. 55', (18, 19)), ('Nocturnes, Op. 62', (20, 21)),
    ('Nocturnes published after his death: E minor, Op. 72 No. 1; C-sharp minor; C minor', (1, 2, 13)),
]
NOCTURNE_NAMES = {1: 'E minor, Op. 72 No. 1', 2: 'C-sharp minor, "Lento con gran espressione"', 3: 'B-flat minor, Op. 9 No. 1',
                  4: 'E-flat major, Op. 9 No. 2', 5: 'B major, Op. 9 No. 3', 6: 'F major, Op. 15 No. 1', 7: 'F-sharp major, Op. 15 No. 2',
                  8: 'G minor, Op. 15 No. 3', 9: 'C-sharp minor, Op. 27 No. 1', 10: 'D-flat major, Op. 27 No. 2', 11: 'B major, Op. 32 No. 1',
                  12: 'A-flat major, Op. 32 No. 2', 13: 'C minor', 14: 'G minor, Op. 37 No. 1', 15: 'G major, Op. 37 No. 2',
                  16: 'C minor, Op. 48 No. 1', 17: 'F-sharp minor, Op. 48 No. 2', 18: 'F minor, Op. 55 No. 1', 19: 'E-flat major, Op. 55 No. 2',
                  20: 'B major, Op. 62 No. 1', 21: 'E major, Op. 62 No. 2'}
MOZART_SONATAS = {1: 'C major, K. 279', 2: 'F major, K. 280', 3: 'B-flat major, K. 281', 4: 'E-flat major, K. 282', 5: 'G major, K. 283',
                  6: 'D major, K. 284', 7: 'C major, K. 309', 8: 'D major, K. 311', 9: 'A minor, K. 310', 10: 'C major, K. 330',
                  11: 'A major, K. 331', 12: 'F major, K. 332', 13: 'B-flat major, K. 333', 14: 'C minor, K. 457',
                  15: 'F major, K. 533, with the Rondo, K. 494', 16: 'F major, K. 547a, with the Variations, K. 54', 17: 'C major, K. 545',
                  18: 'B-flat major, K. 570', 19: 'D major, K. 576'}


def singles(items):
    out, xmas = [], []
    w = lambda i, c, n, p, tr: out.append(_work(i, c, n, p, tr)) or out[-1]  # noqa: E731
    i = 'The_Four_Seasons_Vivaldi-10361'
    tr = tracks_of(items, i)
    w(i, 'Antonio Vivaldi', 'The Four Seasons, Op. 8 Nos. 1–4', 'John Harrison and the Wichita State University Chamber Players',
      [(f, s, re.sub(r'\s+Mvt\s+(\d)\s+', lambda m: f": {ROMAN[int(m.group(1)) - 1]}. ", t)) for f, s, t in tr])
    # Felipe Sarro's own Bach, and two of Alexander Siloti's nine transcriptions, the rest of the upload: works of
    # Siloti's own, which play once published by 1930. The Sinfonia from Cantata 29 was published in Edinburgh in 1909
    # (Methven Simpson), and the Prelude from Cello Suite No. 1 in his Transcriptions for the Young in 1914 (IMSLP, 6 Dec
    # 2026). The other seven carry no date there (Carl Fischer's "n.d.", Gutheil's "[19--?]") and stay off until one
    # is found.
    i = 'Bach_Original_works_and_transcriptions-6556'
    w(i, BACH, 'French Suite No. 4 in E-flat major, BWV 815', 'Felipe Sarro',
      named(tracks_of(items, i, r'French_Suite'), ['Allemande', 'Courante', 'Sarabande', 'Gavotte', 'Menuet', 'Air', 'Gigue']))
    w(i, BACH, 'Sinfonia No. 11 in G minor, BWV 797, and Prelude in E-flat minor, BWV 853', 'Felipe Sarro',
      named(tracks_of(items, i, r'Sinfonia_11|Prelude_8'), ['Sinfonia No. 11 in G minor, BWV 797', 'Prelude in E-flat minor, BWV 853']))
    w(i, BACH, 'Sinfonia, from Cantata BWV 29, transcribed by Alexander Siloti', 'Felipe Sarro', named(tracks_of(items, i, r'Cantata_BWV_29'), ['Sinfonia']))
    w(i, BACH, 'Prelude, from Cello Suite No. 1, BWV 1007, transcribed by Alexander Siloti', 'Felipe Sarro',
      named(tracks_of(items, i, r'Cello_Suite_1_BWV_1007'), ['Prelude']))
    w('Liebestraum', 'Franz Liszt', 'Liebestraum No. 3 in A-flat major, S. 541', 'Martha Goldstein', named(tracks_of(items, 'Liebestraum'), ['Liebestraum No. 3']))
    w('HungarianRhapsodyNo.2', 'Franz Liszt', 'Hungarian Rhapsody No. 2 in C-sharp minor, S. 244', 'Martha Goldstein',
      named(tracks_of(items, 'HungarianRhapsodyNo.2'), ['Hungarian Rhapsody No. 2']))
    w('BlackKeyEtude', 'Frédéric Chopin', 'Étude in G-flat major, Op. 10 No. 5, "Black Key"', 'Martha Goldstein', named(tracks_of(items, 'BlackKeyEtude'), ['Étude']))
    w('Dvorak_Symphony_9', 'Antonín Dvořák', 'Symphony No. 9 in E minor, Op. 95, "From the New World"', 'Columbia University Orchestra',
      named(tracks_of(items, 'Dvorak_Symphony_9'), ['I. Adagio – Allegro molto', 'II. Largo', 'III. Scherzo: Molto vivace', 'IV. Allegro con fuoco']))
    w('Mahler_Symphony_5', 'Gustav Mahler', 'Symphony No. 5', 'Peabody Symphony Orchestra, Hajime Teri Murai',
      named(tracks_of(items, 'Mahler_Symphony_5'), ['I. Trauermarsch', 'II. Stürmisch bewegt, mit größter Vehemenz', 'III. Scherzo', 'IV. Adagietto', 'V. Rondo-Finale']))
    w('1812Overture_201603', 'Pyotr Ilyich Tchaikovsky', '1812 Overture, Op. 49', 'Skidmore College Orchestra', named(tracks_of(items, '1812Overture_201603'), ['1812 Overture']))
    i = 'Complete_Chopin_Nocturnes'
    noct = {int(re.search(r'No\.(\d+)', f).group(1)): (f, s) for f, s, _ in tracks_of(items, i, skip=r'_ALT')}
    for name, nos in CHOPIN_OPUS:
        w(i, 'Frédéric Chopin', name, 'S D Rodrian', [(*noct[n], f'Nocturne in {NOCTURNE_NAMES[n]}') for n in nos])
    i = 'COMPLETE_MOZART_PIANO_SONATAS'
    for f, s, _ in tracks_of(items, i):
        n = int(re.search(r'No\.(\d+)', f).group(1))
        w(i, 'Wolfgang Amadeus Mozart', f'Piano Sonata No. {n} in {MOZART_SONATAS[n]}', 'S D Rodrian', [(f, s, 'Sonata')])
    for book, i, first in ((1, 'Bach_Well-Tempered_Clavier_BOOK_ONE', 846), (2, 'Bach_Well-Tempered_Clavier_BOOK_TWO', 870)):
        tr = tracks_of(items, i)
        for a, b in ((1, 12), (13, 24)):
            part = [(f, s, f'Prelude and Fugue No. {n}, BWV {first + n - 1}') for n, (f, s, _) in enumerate(tr, 1) if a <= n <= b]
            w(i, BACH, f'The Well-Tempered Clavier, Book {book}: Nos. {a}–{b}, BWV {first + a - 1}–{first + b - 1}', 'S D Rodrian', part)
    i = 'HaydnCreation'
    for part, word in ((1, 'One'), (2, 'Two'), (3, 'Three')):
        tr = tracks_of(items, i, rf'^{part}\d\d_')
        w(i, 'Joseph Haydn', f'The Creation, Hob. XXI:2, Part {word}', "St Matthew's Choir",
          [(f, s, re.sub(r'^\d{3}\s+', '', t).replace('Pens', 'Pens').strip()) for f, s, t in tr])
    i, p = 'Handel_Celebration_FirstPresbyterianChurchBryanTexas', 'First Presbyterian Church, Bryan, Texas'
    H = 'George Frideric Handel'
    w(i, H, 'Organ Concerto in F major, Op. 4 No. 5, HWV 293', p, named(tracks_of(items, i, r'Organ_Concerto'), ['I. Larghetto', 'II. Allegro', 'III. Alla siciliana', 'IV. Presto']))
    w(i, H, "Nel dolce dell'oblio, HWV 134", p, named(tracks_of(items, i, r'Chamber_cantat'), ['Recitative', 'Aria', 'Recitative', 'Aria']))
    w(i, H, 'The Arrival of the Queen of Sheba, from Solomon, for organ duet', p, named(tracks_of(items, i, r'Queen_of_Sheba'), ['The Arrival of the Queen of Sheba']))
    w(i, 'Johan Halvorsen', 'Passacaglia for violin and cello, after Handel', p, named(tracks_of(items, i, r'Passacag'), ['Passacaglia']))
    w(i, H, 'Sonata in G minor, for two violas', p, named(tracks_of(items, i, r'two_violas'), ['I. Andante', 'II. Allegro', 'III. Largo', 'IV. Allegro']))
    w(i, H, 'Chandos Anthem No. 6, "As Pants the Hart", HWV 251', p,
      [(f, s, re.sub(r'^.*Cooling Streams - ', '', t).replace('As longs the', 'As pants the')) for f, s, t in tracks_of(items, i, r'Chandos', key=lambda x: natural(x[0][:3]))])
    # Joy to the World, the congregation's hymn: the Christmas programming's alone (Matt's rule for hymns)
    xmas.append(_work(i, 'Lowell Mason, after Handel', 'Joy to the World', p, named(tracks_of(items, i, r'Joy_to_the_World'), ['Joy to the World'])))
    return out, xmas


# ---- The US military bands' concert transcriptions (federal works, in the public domain) ----------------------------
BANDS = [
    ('Overtures', 'United States Navy Band', [('CarnivalOverture', 'Antonín Dvořák', 'Carnival Overture, Op. 92'),
                                              ('DreamofaWitches', 'Hector Berlioz', '"Dream of a Witches\' Sabbath", from Symphonie fantastique'),
                                              ('IlGuarany', 'Antônio Carlos Gomes', 'Il Guarany, overture'),
                                              ('ZampaOverture', 'Ferdinand Hérold', 'Zampa, overture')]),
    ('LightCavalryOvertureAndOtherWarhorses', 'United States Navy Band', [('HungarianRhapsody', 'Franz Liszt', 'Hungarian Rhapsody No. 2'),
                                                                         ('OberonOverture', 'Carl Maria von Weber', 'Oberon, overture'),
                                                                         ('ItalianGirl', 'Gioachino Rossini', "L'italiana in Algeri, overture")]),
    ('BarberOfSeville_719', 'United States Navy Band', [('Largo_Al_Factotum', 'Gioachino Rossini', '"Largo al factotum", from The Barber of Seville')]),
    ('OvertureToTheWasps', 'United States Navy Band', [('Wasps', 'Ralph Vaughan Williams', 'The Wasps, overture, transcribed by Jerry Brubaker')]),
    ('SlavonicDanceNo.8Op.46', 'United States Navy Band Brass Quintet', [('Slavonic', 'Antonín Dvořák', 'Slavonic Dance No. 8, Op. 46')]),
    ('MarchAndProcessionOfBacchusFromsilvia', 'United States Navy Band', [('Bacchus', 'Léo Delibes', '"March and Procession of Bacchus", from Sylvia')]),
    ('MusicOfRichardStrauss', 'United States Marine Band', [('SerenadeForWinds', 'Richard Strauss', 'Serenade for Winds, Op. 7'),
                                                          ('Guntram', 'Richard Strauss', 'Guntram, Op. 25: Prelude to Act 2'),
                                                          ('Parade-marschDes', 'Richard Strauss', 'Parade-Marsch des Regiments Königs-Jäger zu Pferde No. 1'),
                                                          ('Parade-marschCav', 'Richard Strauss', 'Parade-Marsch Cavallerie No. 2'),
                                                          ('Feuersnot', 'Richard Strauss', 'Feuersnot, Op. 50: Love Scene'),
                                                          ('FeierlicherEinzug', 'Richard Strauss', 'Feierlicher Einzug der Ritter des Johanniter-Ordens')]),
]


def bands(items):
    out = []
    for i, band, pieces in BANDS:
        for rx, c, n in pieces:
            tr = tracks_of(items, i, re.escape(rx))
            out.append(_work(i, c, n, band, named(tr, [n.split(', from ')[0].strip('"') if ', from ' in n else n.split(':')[-1].strip() if ':' in n else n])))
    i = 'TheCrownOfIndia'
    out.append(_work(i, 'Edward Elgar', 'The Crown of India, Op. 66', 'United States Marine Band',
                     named(tracks_of(items, i), ['I. Introduction and Dance of the Nautch Girls', 'II. Menuetto', "III. Warriors' Dance",
                                                 'IV. Intermezzo', 'V. March of the Mogul Emperors'])))
    return out


# ---- Eric Pancer's recordings of the University of Chicago and DuPage symphony orchestras -----------------------------
# The doc's 42 concerts (one by the Rockefeller Chapel Choir and Orchestra), in its order; each concert's works
# published in 1930 or earlier, by pdworks.py's rules (a work of 1931 joins on 1 January).
PANCER = ['uso-2004-10-31', 'uso20000527', 'uso20030531', 'uso20031206', 'uso20040131', 'uso20040604', 'uso20041204', 'uso20050129old',
          'uso20050430', 'uso20050603', 'uso20060304', 'uso20060429', 'uso20060603', 'dso20061007old', 'uso20070303', 'uso20080202',
          'dso20080209', 'dso20080315', 'uso20080601', 'dso20081018', 'uso20081206', 'uso20090425', 'uso20090601', 'dso20091017',
          'uso20100130', 'uso20100306', 'uso20100424', 'dso20100516', 'uso20100529', 'dso20101009', 'uso20101204', 'rco20101205',
          'dso20110514', 'dso20111119', 'dso20120212', 'dso20120512', 'dso20121118', 'dso20130316', 'dso20130511', 'dso20131116',
          'dso20140503', 'dupageso-2004-05-22']
CHRISTMAS_CONCERT_WORKS = {('rco20101205', 'Magnificat in D major, BWV 243')}  # the doc's Christmas-only rows, of the season
FULL = {'bach': BACH, 'beethoven': 'Ludwig van Beethoven', 'berlioz': 'Hector Berlioz', 'bizet': 'Georges Bizet', 'borodin': 'Alexander Borodin',
        'brahms': 'Johannes Brahms', 'bruch': 'Max Bruch', 'chadwick': 'George Whitefield Chadwick', 'debussy': 'Claude Debussy',
        'delibes': 'Léo Delibes', 'dukas': 'Paul Dukas', 'dvorak': 'Antonín Dvořák', 'dvořák': 'Antonín Dvořák', 'elgar': 'Edward Elgar',
        'falla': 'Manuel de Falla', 'faure': 'Gabriel Fauré', 'fauré': 'Gabriel Fauré', 'german': 'Edward German', 'glinka': 'Mikhail Glinka',
        'grieg': 'Edvard Grieg', 'haydn': 'Joseph Haydn', 'humperdinck': 'Engelbert Humperdinck', 'lalo': 'Édouard Lalo', 'liszt': 'Franz Liszt',
        'mahler': 'Gustav Mahler', 'mendelssohn': 'Felix Mendelssohn', 'mozart': 'Wolfgang Amadeus Mozart', 'mussorgsky': 'Modest Mussorgsky',
        'rachmaninoff': 'Sergei Rachmaninoff', 'ravel': 'Maurice Ravel', 'respighi': 'Ottorino Respighi', 'rimsky-korsakov': 'Nikolai Rimsky-Korsakov',
        'rossini': 'Gioachino Rossini', 'saint-saens': 'Camille Saint-Saëns', 'saint-saëns': 'Camille Saint-Saëns', 'schubert': 'Franz Schubert',
        'schumann': 'Robert Schumann', 'sibelius': 'Jean Sibelius', 'smetana': 'Bedřich Smetana', 'strauss': 'Richard Strauss',
        'stravinsky': 'Igor Stravinsky', 'tchaikovsky': 'Pyotr Ilyich Tchaikovsky', 'vaughan williams': 'Ralph Vaughan Williams',
        'verdi': 'Giuseppe Verdi', 'wagner': 'Richard Wagner', 'weber': 'Carl Maria von Weber', 'wieniawski': 'Henryk Wieniawski',
        'sarasate': 'Pablo de Sarasate', 'gershwin': 'George Gershwin', 'holst': 'Gustav Holst', 'chabrier': 'Emmanuel Chabrier',
        'massenet': 'Jules Massenet', 'offenbach': 'Jacques Offenbach', 'suppe': 'Franz von Suppé', 'suppé': 'Franz von Suppé',
        'glazunov': 'Alexander Glazunov', 'ippolitov-ivanov': 'Mikhail Ippolitov-Ivanov', 'sousa': 'John Philip Sousa', 'bruckner': 'Anton Bruckner'}


def orchestra(i):
    return ('University of Chicago Symphony Orchestra' if i.startswith('uso') else 'DuPage Symphony Orchestra' if i.startswith(('dso', 'dupageso'))
            else 'Rockefeller Chapel Choir and Orchestra')


def _roman_title(m):
    words = (m.group(2) or '').replace('-', ' ').strip()
    return f'{m.group(1).upper()}.' + (f' {words[:1].upper()}{words[1:]}' if words else '')


def pancer_tracks(items, i):
    """[(composer key, work stem, movement, file, seconds, title)] of a concert, the whole-concert files and the talk out."""
    import pdworks as pw
    it = items[i]
    desc = re.sub(r'Barbara Schubert|Edward German Hall', '', it.get('description') or '')
    desc_comps = {pw.ALIAS.get(m.group(1).lower(), m.group(1).lower()) for m in pw.NAME_RX.finditer(desc)}
    out, last = [], None
    for f, secs, t, *_ in it['tracks']:
        t = (t or '').strip()
        if re.search(r'complete|-09[89]-', f, re.I) or re.match(r'^(dupage symphony orchestra|university of chicago|the 20\d\d cathy|beyond flamenco)', t.lower()) \
                or re.search(r'\b\d{1,2} (january|february|march|april|may|june|july|august|september|october|november|december) 20\d\d', t.lower()):
            continue
        if re.search(r'applause|remarks|announce|intermission|speech|talk|interview|tuning', t + f, re.I) and secs < 300:
            continue
        c = pw.composer_of(t)
        if t:
            body = re.sub(r'^\s*[^:]{2,40}:\s*', '', t) if c else t
            parts = re.split(r'\s+-\s+|\s+–\s+', body, maxsplit=1)
            stem, mvt = parts[0].strip(), (parts[1].strip() if len(parts) > 1 else '')
        else:  # the file's name: dso20131116-002-beethoven-symphony6-mvtI.mp3
            base = re.sub(r'\.mp3$', '', f)
            base = re.sub(r'^(\d{3}-)?[a-z]+-?\d{4}-?\d\d-?\d\d(old)?-\d{2,3}-', '', base)
            m = pw.NAME_RX.match(base.replace('-', ' '))
            if m:
                c = pw.ALIAS.get(m.group(1).lower(), m.group(1).lower())
                base = base[len(m.group(1)):].lstrip('-')
            mm = re.search(r'-?mvt([ivx]+)(?:-(.*))?$', base, re.I)
            stem = base[:mm.start()] if mm else base
            mvt = _roman_title(mm) if mm else ''
            stem = stem.replace('-', ' ')
        if not c:
            m = pw.NAME_RX.search(f.replace('-', ' ').replace('_', ' '))
            if m:
                c = pw.ALIAS.get(m.group(1).lower(), m.group(1).lower())
            elif pw.composer_by_work(stem):
                c = pw.composer_by_work(stem)
            elif last and last[1] == stem:
                c = last[0]
            elif len(desc_comps) == 1:
                c = next(iter(desc_comps))
        out.append((c, stem, mvt, f, secs, t))
        last = (c, stem)
    return out


def fix_text(t):
    """Text decoded twice over ("KrÃ¤ftig", "â€“") as it was written ("Kräftig", "–"): each character back to the byte
    Windows-1252 or Latin-1 gave it, read again as UTF-8."""
    if not re.search('Ã[\u0080-\u00bf]|â€', t):
        return t
    try:
        return bytes(b for ch in t for b in (ch.encode('cp1252') if ord(ch) > 255 else bytes([ord(ch)]))).decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return t


def tidy_name(n):
    """A work's name as the catalog writes them: "in E-flat major, Op. 73"."""
    n = re.sub(r'\b([A-G])[ -](flat|sharp)\b', lambda m: f'{m.group(1)}-{m.group(2)}', n)
    n = re.sub(r'\b(Major|Minor)\b', lambda m: m.group(1).lower(), n)
    return re.sub(r'\bop\.\s*', 'Op. ', n)


def pancer(items):
    import pdworks as pw
    works, xmas = [], []
    for i in PANCER:
        groups = []
        for c, stem, mvt, f, secs, _title in pancer_tracks(items, i):
            key = PANCER_JOIN.get((i, c), {}).get('n') or stem
            if groups and groups[-1]['c'] == c and groups[-1]['stem'] == key:
                groups[-1]['t'].append((f, secs, mvt or stem))
            else:
                groups.append({'c': c, 'stem': key, 't': [(f, secs, mvt or stem)], 'pd': pw.public_domain(c, f'{stem} {mvt}')})
        for g in groups:
            if not g['pd'] or (i, g['stem']) in NOT_PD:
                continue
            join = PANCER_JOIN.get((i, g['c']))
            c, n, mvts = (join['c'], join['n'], join['t']) if join else PANCER_NAMES.get((i, g['stem']), (FULL.get(g['c'], (g['c'] or '').title()), tidy_name(g['stem']), None))
            tr = [(f, secs, fix_text(t)) for f, secs, t in g['t']]
            if mvts:
                tr = named(tr, mvts)
            w = _work(i, c, n, orchestra(i), tr)
            works.append(w)
            if (i, n) in CHRISTMAS_CONCERT_WORKS:
                xmas.append(w)
    return works, xmas


# Off despite a public-domain composer: orchestrations under copyright, or by an orchestrator the upload doesn't name
# in a concert of Shostakovich's (his Khovanshchina is of 1959).
NOT_PD = {('uso20060304', 'Songs and Dances of Death'),  # Shostakovich's orchestration, 1962
          ('uso20060304', "Khovanshchina, Act 1 Prelude 'Dawn on the Moscow River'")}
# One work in several files whose names don't agree: (concert, composer key) to its name and movements.
PANCER_JOIN = {('dso20130316', 'stravinsky'): {'c': 'Igor Stravinsky', 'n': 'Petrushka (1911 version)',
                                               't': ['Part I: The Shrovetide Fair', "Part II: Petrushka's Cell", "Part III: The Moor's Room",
                                                     'Part IV: The Shrovetide Fair, toward evening', 'Russian Dance, again']}}
# (concert, the stem its files give) to (composer, work, movements or None), where the stem won't do.
PASTORAL = ['I. Awakening of cheerful feelings on arrival in the country', 'II. Scene by the brook', 'III. Merry gathering of country folk',
            'IV. Thunderstorm', "V. Shepherd's song: happy and thankful feelings after the storm"]
NEW_WORLD = ['I. Adagio – Allegro molto', 'II. Largo', 'III. Scherzo: Molto vivace', 'IV. Allegro con fuoco']
PANCER_NAMES = {
    ('uso20041204', 'Piano Concerto No. 1 in D-flat major, Op. 10'): ('Sergei Prokofiev', 'Piano Concerto No. 1 in D-flat major, Op. 10', None),
    ('uso20040604', 'Serenade for Strings in C major, Op. 48'): ('Pyotr Ilyich Tchaikovsky', 'Serenade for Strings in C major, Op. 48',
                                                                ['I. Pezzo in forma di sonatina', 'II. Valse', 'III. Élégie', 'IV. Finale (Tema russo)']),
    ('uso20040604', "Feu D'artifice (Fireworks), Op. 4"): ('Igor Stravinsky', "Feu d'artifice (Fireworks), Op. 4", None),
    ('dso20061007old', 'Symphony No. 8 in G Major'): ('Antonín Dvořák', 'Symphony No. 8 in G major, Op. 88', None),
    ('dso20061007old', 'Piano Concerto No. 5 in E flat major, op. 73'): ('Ludwig van Beethoven', "Piano Concerto No. 5 in E-flat major, Op. 73, 'Emperor'", None),
    ('dso20080209', 'La Damoiselle elue'): ('Claude Debussy', 'La Damoiselle élue', ['La Damoiselle élue']),
    ('dso20080209', "Fanfare from 'Le Martyre de Saint-Sebastien'"): ('Claude Debussy', "Fanfare from 'Le Martyre de saint Sébastien'", None),
    ('dso20080315', "Symphony No. 5 in D major, Op. 107 'Reformation'"): ('Felix Mendelssohn', "Symphony No. 5 in D major, Op. 107, 'Reformation'",
                                                                         ['I. Andante – Allegro con fuoco', 'II. Allegro vivace',
                                                                          "III. Andante – IV. Andante con moto: 'Ein feste Burg ist unser Gott'"]),
    ('dso20080315', 'Violin Concerto No. 5 in A minor, Op. 37'): ('Henri Vieuxtemps', 'Violin Concerto No. 5 in A minor, Op. 37', None),
    ('uso20090425', 'Concerto No. 2 in B Minor for Contrabass and Orchestra'): ('Giovanni Bottesini', 'Double Bass Concerto No. 2 in B minor', None),
    ('uso20090425', 'Variations on a Theme of Haydn, op. 56a'): ('Johannes Brahms', 'Variations on a Theme by Haydn, Op. 56a', None),
    ('dso20091017', 'In Natures Realm, Op. 91'): ('Antonín Dvořák', "In Nature's Realm, Op. 91", None),
    ('dso20091017', "Autumn from 'The Seasons'"): ('Edward German', 'The Seasons: Autumn', None),
    ('dso20100516', 'The Seasons'): ('Edward German', 'The Seasons: Spring', None),
    ('uso20100424', 'Symphonic Poem No. 10'): ('Franz Liszt', 'Hamlet, Symphonic Poem No. 10, S. 104', ['Hamlet']),
    ('uso20100424', 'Symphonic Poem No. 4'): ('Franz Liszt', 'Orpheus, Symphonic Poem No. 4, S. 98', ['Orpheus']),
    ('dso20130316', 'Symphonic Poem No. 10, S. 104'): ('Franz Liszt', 'Hamlet, Symphonic Poem No. 10, S. 104', ['Hamlet']),
    ('dso20130316', 'Violin Concerto No. 4 in D Major, Op. 31'): ('Henri Vieuxtemps', 'Violin Concerto No. 4 in D minor, Op. 31: Finale marziale', ['IV. Finale marziale']),
    ('dso20120212', 'symphony no9'): ('Antonín Dvořák', "Symphony No. 9 in E minor, Op. 95, 'From the New World'", NEW_WORLD),
    ('dso20130511', 'manfred overture op115'): ('Robert Schumann', 'Manfred Overture, Op. 115', ['Manfred Overture']),
    ('dso20130511', 'romeo and juliet fantasy overture'): ('Pyotr Ilyich Tchaikovsky', 'Romeo and Juliet, Fantasy Overture', ['Romeo and Juliet']),
    ('dso20130511', 'don quixote op35'): ('Richard Strauss', 'Don Quixote, Op. 35', ['Don Quixote']),
    ('dso20131116', 'nabucco overture'): ('Giuseppe Verdi', 'Nabucco: Overture', ['Overture']),
    ('dso20131116', 'symphony6'): ('Ludwig van Beethoven', "Symphony No. 6 in F major, Op. 68, 'Pastoral'", PASTORAL),
    ('dso20131116', 'pictures'): ('Modest Mussorgsky', 'Pictures at an Exhibition, orchestrated by Maurice Ravel', None),
    ('dso20140503', 'prince igor overture'): ('Alexander Borodin', 'Prince Igor: Overture', ['Overture']),
    ('dso20140503', 'symphonie espagnol'): ('Édouard Lalo', 'Symphonie espagnole, Op. 21: Rondo', ['V. Rondo']),
    ('dso20140503', 'symphony no2'): ('Sergei Rachmaninoff', 'Symphony No. 2 in E minor, Op. 27',
                                     ['I. Largo – Allegro moderato', 'II. Allegro molto', 'III. Adagio', 'IV. Allegro vivace']),
}


def works():
    """Every work of the second round, in the doc's order of their uploads: (works, the Christmas programming's)."""
    items = _load()
    out, xmas = [], []
    for part in (kibbie, ishizaka, onclassical, pancer, singles, bands):
        got = part(items)
        w, x = got if isinstance(got, tuple) else (got, [])
        out += w
        xmas += x
    keys = [(w['i'], w['n']) for w in out]
    if len(keys) != len(set(keys)):
        raise SystemExit('two works with one name in one upload')
    files = [(w['i'], t.split('|')[0]) for w in out + [x for x in xmas if x not in out] for t in w['t']]
    if len(files) != len(set(files)):
        raise SystemExit('a file in two works')
    return out, xmas
