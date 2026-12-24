# Kenya Schools photograph register — Release 15

This release keeps the earlier homepage photograph sequence and adds a separate continuation of 12 institution-specific photo cards immediately below it. The added images are authentic photographs of the named institution's own entrance, gate or campus building; no generated photos, generic compounds, unrelated stock images or signage-only substitutes are introduced.

All mapped Commons photographs are loaded from Wikimedia Commons. The ZIP contains image source URLs and attribution metadata, not image binaries. The site shows author/source/licence details in the image attribution area.

## The 12-card campus continuation

| Institution slug | Main photograph | Author | Licence and source |
|---|---|---|---|
| `strathmore-university` | Management Science Building, Student Centre, Library and campus life gallery | Strathmore University Kenya | CC BY-SA 4.0; https://commons.wikimedia.org/wiki/Category:Strathmore_University |
| `kenya-medical-training-college-karen` | Karen Campus entrance | Sdkb | CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:Kenya_Medical_Training_College_Karen_Campus_entrance.jpg |
| `jomo-kenyatta-university-of-agriculture-and-technology` | JKUAT Main Campus Gate A | Onsomu | CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:JKUAT-Main-Campus-Gate-A.jpg |
| `alupe-university` | Administration Block | Totibine | CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:Alupe_University_Administration_Block.jpg |
| `mount-kenya-university` | Thika Main Campus | Jwkoigi | CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:CT_MKU.png |
| `pwani-university` | Main gate | Queen Asali | CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:Pwani_University_Gate_signage.jpg |
| `brookhouse-school` | Brookhouse School entrance | safaritravelplus | CC0 1.0; https://commons.wikimedia.org/wiki/File:Brook_House_School.jpg |
| `machakos-university` | Main gate | Giovanni Cerretani | CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:Machakos_University_gate.jpg |
| `kca-university` | Main campus, Ruaraka | Eddie Ogyner | CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:KCA_University.jpg |
| `aga-khan-academy-mombasa` | Aga Khan Academy Mombasa campus | Danish Dhamani | CC BY-SA 3.0; https://commons.wikimedia.org/wiki/File:Aga_Khan_Academy,_Mombasa.JPG |
| `st-pauls-university` | St. Paul's University Nairobi Campus at Church House | Stephen Wanjau | CC BY-SA 3.0; https://commons.wikimedia.org/wiki/File:Church_house.jpg |
| `technical-university-of-kenya` | Technical University of Kenya landmark building | Harryamwayi | CC BY-SA 4.0; https://commons.wikimedia.org/wiki/File:The_Technical_University_of_Kenya.jpg |

## Earlier image streak — retained

The original homepage photo selection is retained as its own first section. The 12 continuation profiles are intentionally kept out of that first query when they are the profiles seeded by the Release 14/15 showcase importer. This prevents new records from displacing the earlier photo cards. The new cards are selected in the order above and shown as the immediate continuation below the original streak.

Other existing institution photo mappings remain in place, including Alliance High School, University of Nairobi, Kenyatta University, Mang'u High School, Kenya High School and Maseno School. No old photo mapping has been removed by this patch.

## Corrected images

- Mount Kenya University now uses its Thika Main Campus photograph, rather than the Nakuru branch image.
- Pwani University now uses its main gate photograph, rather than the weak grounds photograph.
- The Release 14 default covers for only those two exact Wikimedia URLs are safely migrated to the corrected photo. User-supplied covers are not replaced.

## Profiles deliberately left without a campus photograph

Kenya Utalii College, Potterhouse School, SABIS International School – Runda and Chuka University remain available as directory profiles, but they are not given random, low-quality or signage-only substitutes. Exact-match images meeting the visual standard were not confirmed for this update. Their profiles can receive institution-supplied or otherwise authorised photographs through the normal owner/admin workflow.

The St. Paul's image is specifically the Nairobi Campus at Church House, not the Limuru main campus; the caption and source record identify it accurately.

## Licensing and preservation

CC BY-SA images require appropriate author attribution, a link to the licence and an indication of changes where applicable. This patch does not crop, modify or redistribute image binaries. Commons image URLs are used as source references and images are displayed in the site with attribution.

The `apply_real_photo_defaults()` routine is narrowly scoped:

- It replaces only the two known Release 14 default URLs documented above.
- It preserves custom cover URLs and every non-placeholder gallery item, including user-uploaded `/uploads/...` files.
- It fills a missing cover/gallery only when no existing user-supplied media is present.
- It does not delete or replace the site's SQLite database or upload directory.

The school website values remain stored for owner/admin management where applicable, but Release 15 removes external school-website links from public home/profile presentation. Internal Kenya Schools profile links remain.
