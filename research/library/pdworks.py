# SPDX-License-Identifier: MPL-2.0
"""Which works in a concert recording are public domain in the US (published 1930 or earlier), by composer and work
(research/library/nocturne_more.py, for the University of Chicago and DuPage symphony orchestras' concerts).
A composer in SAFE wrote nothing still under copyright that these concerts play; one in DATED has works on both sides,
told apart by the work's name; anyone else is treated as under copyright."""
import re
SAFE = set('''bach handel vivaldi telemann purcell corelli scarlatti rameau couperin gluck haydn mozart beethoven schubert weber rossini
donizetti bellini berlioz mendelssohn chopin schumann liszt wagner verdi gounod offenbach franck bruckner brahms saint-saens saint-saëns
bizet mussorgsky moussorgsky tchaikovsky dvorak dvořák grieg rimsky-korsakov borodin smetana faure fauré massenet delibes chabrier
humperdinck mahler debussy satie puccini leoncavallo mascagni albeniz albéniz granados sarasate wieniawski dukas lalo chausson glinka
arensky lyadov liadov glazunov ippolitov-ivanov scriabin suppe suppé sousa elgar coleridge-taylor parry stanford sullivan macdowell
chadwick joplin herbert busoni janacek janáček nielsen german reznicek waldteufel fucik fučík ponchielli boito paganini bruch
vieuxtemps chaminade mascagni cui balakirev tartini pachelbel albinoni boccherini cherubini clementi czerny hummel field gottschalk
bottesini khachaturian_never'''.split()) - {'khachaturian_never'}
DATED = {
    'strauss': (r'blue danube|danube|emperor waltz|kaiser|vienna woods|wiener|fledermaus|radetzky|zigeuner|gypsy baron|tritsch|pizzicato|'
                r'perpetuum|thunder|lightning|annen|champagne|don juan|till|zarathustra|quix|heldenleben|alpen|alpine|death and transfig|'
                r'tod und|salome|seven veils|macbeth|aus italien|serenade|burleske|horn concerto no\.? ?1|domestica|rosenkavalier(?!.*suite)', r'four last|metamorphosen|oboe concerto|rosenkavalier.*suite|suite.*rosenkavalier'),
    'rachmaninoff': (r'symphony no\.? ?[12]\b|piano concerto no\.? ?[123]\b|isle of the dead|vocalise|prelude|the bells|caprice|aleko|'
                     r'elegie|polichinelle|etudes|moments musicaux|vespers|cello sonata|trio', r'paganini|symphonic dances|symphony no\.? ?3|concerto no\.? ?4'),
    'rachmaninov': None,
    'sibelius': (r'finlandia|valse triste|karelia|symphony no\.? ?[1-7]\b|violin concerto|en saga|swan of tuonela|lemmink|tapiola|pelleas|'
                 r'kuolema|romance|night ride|oceanides|belshazzar', r'andante festivo'),
    'ravel': (r'bol[eé]ro|la valse|daphnis|mother goose|m[eè]re l.oye|pavane|rapsodie|tombeau|alborada|valses nobles|sh[eé]h[eé]razade|'
              r'introduction and allegro|string quartet|trio|tzigane|jeux d.eau|gaspard|miroirs|sonatine|habanera|pictures', r'concerto in g|left hand|don quichotte'),
    'respighi': (r'pines|pini|fountains|fontane|festivals|feste romane|roman festivals|ancient airs.*(no\.? ?[12]\b|suite [12]\b)|birds|uccelli|'
                 r'boutique|church windows|vetrate|trittico botticelliano', r'suite no\.? ?3|suite 3'),
    'stravinsky': (r'fire ?bird|oiseau de feu|petrushka|petrouchka|rite of spring|sacre|fireworks|feu d.artifice|scherzo fantastique|pulcinella|'
                   r'histoire|soldier|symphony of psalms|noces|octet|apoll|oedipus|symphonies of wind|baiser', r'1945|1947|jeu de cartes|dumbarton|'
                   r'symphony in c|symphony in three|danses concertantes|ebony|agon|circus polka|greeting'),
    'prokofiev': (r'classical symphony|symphony no\.? ?1\b|piano concerto no\.? ?[123]\b|three oranges|scythian|violin concerto no\.? ?1\b',
                  r'peter|romeo|kij[eé]|symphony no\.? ?[2-7]|cinderella|nevsky|stone flower'),
    'shostakovich': (r'symphony no\.? ?1\b', r'.'),
    'vaughan williams': (r'tallis|lark ascending|sea symphony|symphony no\.? ?1\b|pastoral symphony|symphony no\.? ?3\b|folk song suite|wasps|'
                         r'toccata marziale|norfolk rhapsody|fen country|house of life|songs of travel|on wenlock|mystical songs',
                         r'greensleeves|windsor|five variants|serenade to music|dona nobis|symphony no\.? ?[2456789]\b|london symphony'),
    'falla': (r'amor brujo|ritual fire|three.cornered|sombrero|nights in the gardens|noches|vida breve|master peter|retablo|harpsichord concerto|'
              r'spanish dance|danza', r'atl[aá]ntida'),
    'gershwin': (r'rhapsody in blue|american in paris|concerto in f|preludes', r'cuban|porgy|i got rhythm|second rhapsody|lullaby'),
    'holst': (r'planets|st\.? paul|first suite|second suite|beni mora|egdon|perfect fool|hymn of jesus|somerset|moorside', r'brook green|hammersmith'),
    'kodaly': (r'h[aá]ry|marossz[eé]k|psalmus', r'galanta|peacock'),
    'kodály': None,
    'bartok': (r'romanian folk dances|dance suite|mandarin|bluebeard|piano concerto no\.? ?1\b|string quartet no\.? ?[1-4]\b|allegro barbaro|'
               r'for children|wooden prince', r'concerto for orchestra|music for strings|piano concerto no\.? ?[23]|divertimento|viola'),
    'bartók': None,
    'gliere': (r'red poppy|symphony no\.? ?3|ilya', r'harp concerto|horn concerto'),
    'glière': None,
    'milhaud': (r'cr[eé]ation du monde|le boeuf|scaramouche(?!)|saudades', r'scaramouche|suite fran|kentuckiana'),
    'poulenc': (r'les biches|aubade|concert champ', r'.^'),
    'villa-lobos': (r'.^', r'.'),
}
for k in list(DATED):
    if DATED[k] is None:
        DATED[k] = DATED[{'rachmaninov': 'rachmaninoff', 'kodály': 'kodaly', 'bartók': 'bartok', 'glière': 'gliere'}[k]]
ALIAS = {'vw': 'vaughan williams', 'vaughan-williams': 'vaughan williams', 'tchaikowsky': 'tchaikovsky', 'tschaikowsky': 'tchaikovsky',
         'rachmaninov': 'rachmaninoff', 'r. strauss': 'strauss', 'j. strauss': 'strauss', 'resphighi': 'respighi'}
NAMES = sorted(SAFE | set(DATED) | set(ALIAS) | {'shostakovich', 'copland', 'barber', 'bernstein', 'williams', 'piazzolla', 'britten', 'walton',
                                               'hindemith', 'grofe', 'grofé', 'anderson', 'ives', 'myaskovsky', 'deak', 'kraft', 'scelsi',
                                               'carrizo', 'orff', 'rodrigo', 'ginastera', 'bourgeois', 'meyer', 'wen', 'larsen', 'ellington',
                                               'arnold', 'tower', 'adams', 'glass', 'part', 'pärt', 'gorecki', 'górecki', 'rutter', 'lauridsen',
                                               'whitacre', 'jenkins', 'zwilich', 'higdon', 'corigliano', 'schwantner', 'daugherty', 'golijov',
                                               'turina', 'albéniz', 'moncayo', 'marquez', 'márquez', 'revueltas', 'chavez', 'chávez'}, key=len, reverse=True)
NAME_RX = re.compile(r'\b(' + '|'.join(re.escape(n) for n in NAMES) + r')\b', re.I)


def composer_of(text):
    m = re.match(r'^\s*([^:]{2,40}):', text or '')
    if m:
        c = m.group(1).strip().lower()
        c = ALIAS.get(c, c)
        mm = NAME_RX.search(c)
        return ALIAS.get(mm.group(1).lower(), mm.group(1).lower()) if mm else c
    return None


def public_domain(composer, work):
    """True, False, or None (composer unknown)."""
    if not composer:
        return None
    c = ALIAS.get(composer, composer)
    if c in SAFE:
        return True
    if c in DATED:
        pd, notpd = DATED[c]
        w = re.sub(r'[-_]+', ' ', (work or '').lower())
        if re.search(notpd, w):
            return False
        return bool(re.search(pd, w))
    return False

# A work named without its composer: the composer by the work's name
BY_WORK = [(r'roman carnival|corsaire|symphonie fantastique|benvenuto', 'berlioz'), (r'roma symphony|carmen|arlesienne', 'bizet'),
           (r'pines of rome|fountains of rome|roman festivals', 'respighi'), (r'rheingold|valkyrie|siegfried|tannh|lohengrin|tristan|meistersinger|dutchman', 'wagner'),
           (r'nutcracker|swan lake|sleeping beauty|1812|romeo and juliet fantasy', 'tchaikovsky'), (r'messiah|water music|royal fireworks', 'handel')]


def composer_by_work(work):
    w = (work or '').lower()
    return next((c for rx, c in BY_WORK if re.search(rx, w)), None)
