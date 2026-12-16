# Passive Entry ("Keyless Open" / touch-to-unlock) on the 2026 Silverado 1500 Custom: Factory Status and GM-OEM Retrofit Path

> **How these notes were gathered.** In this session, page fetches failed for gmauthority.com, kbb.com, gm-trucks.com, and contentdelivery.ext.gm.com, which hosts the GM owner's manual PDFs. They were blocked by the session's network allowlist. As a result, every finding below comes from search-engine result snippets, not full-page reads. The search tool summarized those snippets, so treat any quoted wording as approximate. I could not open the primary GM documents (the 2026 order guide and the 2026 owner's manual PDF), and claims that depend on them are marked **unverified**. To check them, allow those hosts and re-read the pages.

## Q1. Factory status: what key and entry hardware does the 2026 Silverado 1500 Custom get?

### Takeaway
Since the 2022 refresh, every Silverado 1500 trim, Custom included, has had push-button start and a remote keyless entry (RKE) fob as standard. Passive entry, which GM calls **"Keyless Open"** and codes as **RPO AVJ "Keyless Open and Start"**, is **standard on LT and above**. It does **not appear to be offered on the Custom or Custom Trail Boss**, not even through the Custom Convenience Package. No primary 2026 GM order guide was reachable to confirm that last point, so it is **unverified for MY2026**.

### Cited Findings
- **Push-button start became standard across the 1500 lineup with the refreshed 2022 model.** It had previously been missing on WT, Custom, and Custom Trail Boss. — [GM Authority, Nov 2021](https://gmauthority.com/blog/2021/11/refreshed-2022-chevy-silverado-gets-standard-push-button-start/)
- **On the 2024 Silverado 1500, proximity key fobs (RPO AVJ) came with the LT, RST, LT Trail Boss, ZR2, LTZ, and High Country**, according to GM Authority's report on buyers receiving the extra fobs they had ordered. The Custom is not in that list. — [GM Authority, Jun 2024](https://gmauthority.com/blog/2024/06/chevy-silverado-1500-buyers-to-get-the-extra-keyfobs-they-ordered/) (snippet only; page not fetched)
- **RPO meanings, from third-party RPO decoders (not GM primary sources):**
  - AVJ = "Keyless Open and Start, includes remote keyless entry" — [DecodeRPO (2025 Silverado EV page)](https://decoderpo.com/order_guide/chevrolet_truck/2025/silverado_ev/standart_equipment); [GM-Trucks: Full list of 2023 Silverado 1500 RPO codes](https://www.gm-trucks.com/full-list-of-2023-chevy-silverado-1500-rpo-codes/)
  - AQQ = Remote Keyless Entry, the non-passive version.
  - ATH = "Keyless Open and Power On/Start." The go-parts handle guides use "passive entry system, also known as keyless open (RPO code ATH)." — [go-parts door handle guide](https://www.go-parts.com/garage/exterior-door-handle-chevrolet-colorado-gmc-canyon-chevrolet-silverado-1500-2015-2026)
  - **The sources conflict:** GM Authority and the RPO list tie the Silverado's passive entry to AVJ, while go-parts uses ATH. One possible explanation is that ATH was the 2019–2021 or SUV code and AVJ is the code on 2022+ trucks. That explanation is **unverified**.
- **Custom Convenience Package (2026), as described in dealer listings:** remote vehicle starter system, electric rear-window defogger, LED cargo-area lighting, EZ Lift power lock-and-release tailgate, and a theft-deterrent system. **Keyless Open is not listed.** "Keyless Open and Start" appears instead in the **LT** trim's Convenience Package listings. — [Clark Chevrolet 2026 Custom listing](https://www.clarkchevrolet.com/new-McAllen-2026-Chevrolet-Silverado+1500-Custom-1GCPABEK2TZ479085); [Butler Chevrolet 2026 LT listing](https://butlercars.com/inventory/New-2026-Chevrolet-Silverado_1500-LT-1GCPACED0TZ477181); [Le Mars Chevy 2026 package guide](https://www.lemarschevy.com/research-silverado-1500-packages.html)
- **Le Mars Chevy's 2026 trim breakdown** lists remote start as the Custom's key feature. It lists "Keyless Open and Start" as one of the features the **LT adds** on top of most Custom content. — [Le Mars Chevy 2026 Silverado 1500 trims](https://www.lemarschevy.com/research-silverado-1500-trims.html)
- **Conflicting evidence:** Some 2026 Custom dealer listings show "Keyless Start" or "Keyless Open and Start (AVJ)" among their features. KBB's standard-feature list for the 2026 Custom Double Cab shows push-button start and remote keyless entry, but not passive entry. The search summary judged the dealer "Keyless Open and Start" entries on Custom units to be likely data-feed errors or conflation with push-button "keyless start." — [DealerRater 2026 Silverado listing (AVJ)](https://www.dealerrater.com/classifieds/2026-Chevrolet-Silverado-1500-ad-2GCUKEED9T1208455-110746/); [KBB 2026 Custom Double Cab](https://www.kbb.com/chevrolet/silverado-1500-double-cab/2026/custom); [Capital One 2026 Custom listing](https://www.capitalone.com/cars/vehicle-details/2026/Chevrolet/Silverado+1500/Custom/1GCPKBEK1TZ414872)
  - Note: the VIN prefix on the DealerRater AVJ listing (2GCUK…ED) suggests an LT/RST-type build rather than a Custom (1GCP…BEK). This is my inference.
- **An owner reported a Custom with push-button start but no passive entry**, in a thread titled "Custom no keyless entry but push button start seems dumb." The thread concerns a 2024 HD truck, not the 1500, and is anecdotal. — [GM-Trucks forum](https://www.gm-trucks.com/forums/topic/263070-2wd-got-big-also-custom-no-keyless-entry-but-push-button-start-seems-dumb/)
- **The 2026 GM fleet 9C1 spec guide** lists "Keyless Open and Start with two RKE transmitters" alongside push-button start. This is a police and fleet document and does not describe Custom retail content. — [GM Upfitter 2026 Silverado 9C1 Specification Guide (Apr 2026)](https://www.gmupfitter.com/wp-content/uploads/2026/04/2026-Silverado-9C1-Specification-Guide-041426.pdf)
- **How GM's Keyless Open works:** it is a **push button on the front door handle**, not a capacitive "touch" sensor.
  - With the key within about 1 m (3 ft), pressing the driver-handle button unlocks the driver's door. The passenger-handle button, where equipped, unlocks all doors.
  - The "Keyless Access" settings are under Settings > Vehicle > Remote Lock, Unlock, Start.
  - Sources: [2026 Silverado 1500 Owner's Manual (GM PDF)](https://contentdelivery.ext.gm.com/content/dam/cope/en_us/public/pdf_assets/active/owners_manuals_browse/2026/chevrolet/silverado_1500/26_CHEV_Silverado_1500_OM_en_US_U_86595939C_2026JUN15_3P.pdf) (snippet-level only; PDF not fetched); [Chevrolet support: How to Operate Keyless Open](https://www.chevrolet.com/support/vehicle/security/operate-keyless-open)

### Inferences
- The 2026 Custom most likely has push-button start, an RKE fob, and a mechanical key blade inside the fob. It most likely does **not** have Keyless Open, and Keyless Open is most likely **not orderable** on that trim.
- Owners should confirm on their own truck by checking the glovebox Service Parts ID label or the QR code on the door-jamb label for **AVJ** (or ATH) versus **AQQ**. A simpler test: check whether the front door handles have a small black rubber button.

### Gaps
- I could not open the official 2026 GM order guide (fleetorderguide or gmfleetorderguide). So I could not confirm the "AVJ — not available on 1CX" cell, or whether AVJ is "N/A" or a free-standing option on the Custom or Custom Trail Boss.
- Chevrolet.com build-and-price was not checked; the fetch was blocked.

## Q2. Did key or entry content change for 2026, and how does the platform architecture apply?

### Takeaway
I found no evidence of a key or entry change on the Custom between MY2025 and MY2026. One change is documented on higher trims:
- **For 2022, GM dropped the rear-door handle buttons**, leaving Keyless Open on the **front doors only**. That front-only setup is what 2022–2026 passive-entry trucks have.
- **For 2027, GM is bringing back the buttons on all four doors** for the Z71, Trail Boss, ZR2, and High Country.

The 2026 truck is still the T1XX (T1) platform. It is on the post-2022.5-refresh VIP (Vehicle Intelligence Platform, also called Global B) electrical architecture.

### Cited Findings
- T1 trucks launched for 2019 with lock and unlock buttons on all four doors. GM dropped the rear-door buttons for 2022, leaving keyless access on the front doors only. For **2027**, the Silverado 1500 brings the four-door buttons back on the Z71 package, Trail Boss, ZR2, and High Country. GM had not given a full equipment breakdown for every 2027 trim. — [GM Authority, Jul 2026](https://gmauthority.com/blog/2026/07/2027-chevy-silverado-gmc-sierra-return-lock-unlock-buttons-on-all-four-doors/) (snippet only)
- The 2022 Silverado 1500 refresh brought standard push-button start across the lineup. — [GM Authority, Nov 2021](https://gmauthority.com/blog/2021/11/refreshed-2022-chevy-silverado-gets-standard-push-button-start/)
- Third-party Techline Connect material notes that later GM platforms using the Global B / VIP electrical architecture "can use newer communication methods and additional security requirements." — [Techroute66 GM SPS2/GDS2 guide](https://techroute66.com/gm-sps2-gds2-tech2win-guide) (vendor source)

### Inferences
- The Custom would not be one of the trims getting four-door buttons for 2027, since the Custom Trail Boss is not the "Trail Boss" trim named. That is **unverified**.
- Retrofit evidence from 2019–2021 (Global A) trucks should **not** be assumed to apply to a 2026 VIP truck. VIP modules are security-signed and must be programmed online against GM's VIN records.

### Gaps
- I did not find a primary GM source naming the 2026 Silverado 1500's body control module (BCM) part or variant, or confirming any 2026-specific change on the Custom.

## Q3. What hardware does passive entry need on a T1XX truck, and does the Custom have it?

### Takeaway
A passive-entry retrofit would need all of the following:
- front outside door handles with request (lock/unlock) buttons and the integrated low-frequency (LF) antennas
- interior and exterior LF antennas
- a passive-entry-capable key fob
- a BCM that is configured, or has the right variant, for passive entry

The Custom's standard fob appears to be the **non-passive** 5-button smart key, **GM 13548437 ("Exc. Passive Entry")**. Vendor guides say trucks without the option have a different harness and BCM content. **The specific circuits and pins populated in a 2026 Custom's door harness are unverified.**

### Cited Findings
- Passive-entry and non-passive handles are **not interchangeable**, and the correct part is chosen by RPO code. — [go-parts door handle guide (2015–2026)](https://www.go-parts.com/garage/exterior-door-handle-chevrolet-colorado-gmc-canyon-chevrolet-silverado-1500-2015-2026); [PartsGeek: AC Delco 84462077, rear, excludes ATH/extended-range passive entry](https://www.partsgeek.com/gsfrnrv-chevrolet-silverado-1500-door-handle.html)
- **Passive-entry handle part numbers.** Most of these listings are for **2019–2022**; fitment on a 2026 truck is **unverified**.
  - **GM 13526766:** paint-to-match, for "passive entry system… keyless open (RPO ATH)." — [go-parts passive-entry handle failure guide](https://www.go-parts.com/garage/exterior-door-handle-chevrolet-silverado-1500-gmc-sierra-1500-chevrolet-tahoe-2019-2025)
  - **GM 13526767:** 2019–2022 front outside handle, primed, with passive entry. — [eBay listing](https://www.ebay.com/itm/266394166837)
  - **GM 13561494:** also listed as paint-to-match with passive entry. Its position (front or rear) was not confirmed. — [go-parts guide](https://www.go-parts.com/garage/exterior-door-handle-chevrolet-colorado-gmc-canyon-chevrolet-silverado-1500-2015-2026)
  - **Chrome passive-entry set (from a forum post):** 84484423 (front handle, ×2); 84484424 (rear handle, ×2); 84496194 (cover without keyhole, ×3); 84496226 (cover with keyhole, ×1). — [GM-Trucks "Chrome Door Handle Upgrade?" thread](https://www.gm-trucks.com/forums/topic/223482-chrome-door-handle-upgrade/) (anecdotal, 2019–2025 forum)
  - **Chrome set for "keyless/passive entry on all 4 doors":** 84807766, 84807768, 84496226, 84496194. This is all-four-door content, which suggests 2019–2021 trucks. — [eBay listing](https://www.ebay.com/itm/266243279895)
  - **AC Delco 84807766:** chrome front handle, listed for 2023–2024 2500 HD with "extended-range passive entry." — [PartsGeek](https://www.partsgeek.com/ysvp3yp-chevrolet-silverado-2500-hd-door-handle.html)
- The passive-entry handle is a switch plus antenna that talks to the BCM, which checks that the fob is present and then actuates the locks. Vendor guides call the handle itself "plug-and-play" with no programming on **replacement**. Keyless-entry antennas are likewise described as passive plug-and-play parts. — [go-parts handle guide](https://www.go-parts.com/garage/exterior-door-handle-chevrolet-silverado-1500-gmc-sierra-1500-chevrolet-tahoe-2019-2025); [go-parts keyless entry antenna guide (2021–2025)](https://www.go-parts.com/garage/keyless-entry-antenna-chevrolet-silverado-1500-gmc-yukon-chevrolet-tahoe-2020-2025)
- On trucks without the ATH passive-entry option, the wiring harness and BCM are different. — [go-parts handle guide](https://www.go-parts.com/garage/exterior-door-handle-chevrolet-silverado-1500-gmc-sierra-1500-chevrolet-tahoe-2019-2025) (vendor claim; no harness pinout cited)
- **Key fob part numbers:**
  - **GM 13548437:** 5-button smart key for 2022–2025 Silverado (FCC ID YG0G21TB2). A parts-catalog description reads "keyless ignition with remote engine start… **Exc. Passive Entry**." — [eBay listing](https://www.ebay.com/itm/266767775963); [UHS Hardware (sister fob 13548436)](https://www.uhs-hardware.com/products/2022-2024-chevrolet-silverado-1500-3-button-smart-key-pn-13548436-yg0g21tb2-aftermarket); [AutoNation Parts keyless entry components catalog](https://www.autonationparts.com/v-2022-chevrolet-silverado-1500-ltd--ltz--5-3l-v8-gas/electrical--keyless-entry-components)
  - **GM 13522854:** listed as a "Passive Entry" fob on a 2022 3500 HD catalog page. It was not confirmed for the 2026 1500. — [AutoNation Parts 2022 3500HD](https://www.autonationparts.com/v-2022-chevrolet-silverado-3500-hd--lt--6-6l-v8-gas/electrical--keyless-entry-components)
  - **GM 13545334 and 13545335:** a 2026 GM service bulletin lists these fob numbers, without and with remote start, for fleet vehicles. Their passive or non-passive status is unclear. — [NHTSA TSB MC-11031709 (2026)](https://static.nhtsa.gov/odi/tsbs/2026/MC-11031709-0001.pdf)
- **Fob programming is restricted:** sources say DIY on-board fob programming is not possible on 2021+ GM trucks. Fobs are learned through a dealer-level tool session with the BCM, which takes about 10–15 minutes and needs an internet connection. — [go-parts key fob guide (2021–2026)](https://www.go-parts.com/garage/keyless-entry-transmitter-chevrolet-silverado-1500-gmc-sierra-1500-chevrolet-silverado-2500-2021-2026)

### Inferences
- Because the standard Custom fob appears to be "Exc. Passive Entry," a retrofit would need a passive-entry fob as well as new handles. The BCM would also have to be told that passive entry is present, and that configuration is held centrally by GM against the VIN.
- Push-button start is already standard, so a Custom retrofit would **not** need an ignition-switch or start-button swap. The gap is only the door-handle request switches, the exterior/handle LF antennas, the fob type, and the BCM configuration.

### Gaps
- I found no GM part number for the 2026 BCM, the passive-entry LF antennas, or the door-harness pigtails. GM parts catalog pages (gmpartsdirect, gmpartsgiant) could not be fetched in this session.
- Whether the Custom's front-door harness already carries the handle-switch and antenna circuits is **unverified**. No wiring diagram or pinout was accessible.

## Q4. Is dealer programming or feature enablement required, and can a VIP truck have options added after the build?

### Takeaway
Yes, programming would be required. On these trucks, BCM options are programmed through GM's SPS2 / Techline Connect against the VIN's build record. Forum reports say dealers will not, or cannot, add factory options the truck did not ship with. No documented GM procedure to add AVJ after the build was found.

Official per-VIN SPS2 access has historically been reported at about **$40–45 per VIN**. That figure is anecdotal; no official 2025–2026 ACDelco TDS price sheet was found.

### Cited Findings
- A 2022 Silverado Custom owner asking about passive-entry door handles was told that "GM corporate does not permit the Dealers to 'flash' or upload software to the vehicles" to add features. — [SilveradoSierra.com "Passive entry" thread](https://www.silveradosierra.com/threads/passive-entry.753579/) (anecdotal)
- On older (2014–2018, pre-T1) trucks, forum consensus was that proximity entry "is not possible… needs programming the dealer won't do. If you can't get the BCM reprogrammed then you can't get the proximity stuff to work at all." — [GM-Trucks "Keyless Entry 2016 Silverado"](https://www.gm-trucks.com/forums/topic/229841-keyless-entry-2016-silverado/) (**older generation; does not apply directly to 2026**)
- If the BCM or receiver module is replaced, it **must** be programmed with GM Techline Connect / SPS. That pairs the module to the BCM and the VIN. — [go-parts keyless entry receiver guide (2020–2025)](https://www.go-parts.com/garage/keyless-entry-receiver-gmc-sierra-1500-chevrolet-silverado-1500-gmc-yukon-2020-2025)
- **SPS2 access pricing (anecdotal):**
  - Forum users report about $45 per VIN for SPS2 access through ACDelco TDS, and about $40 per VIN in another recollection. — [diag.net "SPS subscription cost question"](https://diag.net/discussion/sn0x5t1pvvduwyw6p6vmvzk4ug); [diag.net "SPS2 Subscription options"](https://diag.net/discussion/sb7pzjxuvfhwyc1h79lbvisnti)
  - A full one-year Techline Connect subscription (SI, programming, and diagnostics) was quoted at **$4,328**. — [diag.net "Question for Techline Connect users"](https://diag.net/discussion/smuwodw3n8toqze9h5goyruasj)
  - The official portal is ACDelco TDS (acdelcotds.com), reached through GM Parts' diagnostic resources page. — [GM Parts diagnostic support resources](https://www.gmparts.com/technical-resources/diagnostic-support-resources)
- **Gray-market resellers** advertise "feature activation" and unlimited-VIN SPS2 access: $399 per month (Nexus Auto); $1,599 (Techroute66); $249 per month or $1,800 per year (MHH Auto forum resellers). These are **unofficial and likely violate GM's terms of service**. Do not recommend them. — [Nexus Auto](https://www.nexus-auto.net/products/gm-techline-connect-sps2-1month-online-dealer); [Techroute66](https://techroute66.com/product/gm-usa-online-subscription-techline-connect-sps2-and-gds2); [MHH Auto thread](https://mhhauto.com/printthread.php?tid=518803)

### Inferences
- Official SPS2 can only flash the calibrations that match the VIN's GM build record, and the Custom's record lacks AVJ. Buying the parts plus a $45 VIN pass therefore probably **cannot** enable passive entry by the official route. Changing the build record would need GM or dealer intervention, which forum reports say is refused.
- An OEM passive-entry retrofit on a 2026 VIP Custom should be rated **Hard / not realistically DIY-able**, with a high risk of ending up with non-working parts.

### Gaps
- I found no GM bulletin or documented procedure for adding AVJ or ATH after the build on any VIP truck.
- I found no typical dealer programming fee specific to this job. General BCM programming labor is often about one hour of shop time, but I found no cited figure.

## Q5. Is there any documented successful retrofit on a 2019–2026 T1XX truck?

### Takeaway
I found **no documented successful GM-OEM passive-entry retrofit on any T1XX Silverado or Sierra**, either 2019–2021 Global A or 2022.5+ VIP. A vendor guide mentions **Boost Auto Parts** kits with harnesses that "allow you to add passive entry to trucks that did not come with it." Compatibility with a 2026 VIP Custom is **unverified**. The forum successes I found are for plain RKE fob adds on 2014–2018 trucks, which is a different feature on an older platform.

### Cited Findings
- **Vendor claim:** aftermarket companies "like Boost Auto Parts offer complete kits with wiring harnesses that allow you to add passive entry to trucks that did not come with it from the factory." — [go-parts handle guide](https://www.go-parts.com/garage/exterior-door-handle-chevrolet-silverado-1500-gmc-sierra-1500-chevrolet-tahoe-2019-2025) (vendor; no product page reviewed; MY and VIP compatibility unverified)
- **Successes on older trucks:** owners of 2014–2018 trucks report adding **remote** keyless entry, not passive entry. One 2018 Custom owner said the Dorman 99355 fob "worked flawlessly" after dealers had said it was impossible. This is not passive entry and not T1. — [GM-Trucks: add RKE to 2018 Silverado Custom](https://www.gm-trucks.com/forums/topic/211142-add-remote-keyless-entry-to-2018-silverado-1500-custom/); [GM-Trucks: WT keyless thread](https://www.gm-trucks.com/forums/topic/214749-another-can-my-wt-silverado-without-keyless-entry-have-it-added-thread/) (**pre-T1; not applicable to 2026**)
- **Related Tahoe/Yukon forum view:** retrofitting keyless start or entry is "more complicated than a simple BCM swap" because it also needs the antennas and the door handles with lock/unlock buttons. — [TahoeYukonForum push button start thread](https://www.tahoeyukonforum.com/goto/post?id=1113712) (anecdotal; generation unclear)

### Inferences
- Because there are no T1/VIP success reports while there are many "dealer says impossible" reports, the honest verdict for an OEM passive-entry retrofit on a 2026 Custom is **"not recommended for DIY; likely not achievable without GM build-record changes."**

### Gaps
- I did not search Reddit r/Silverado or YouTube directly for 2022+ retrofits; the search results surfaced none.
- I did not verify a Boost Auto Parts product page for 2022+ Silverado passive entry.

## Q6. OEM parts prices

### Takeaway
Few prices could be confirmed because GM parts catalog sites could not be fetched. No reliable USD prices were captured for the passive-entry handles, LF antennas, BCM, or passive fob. **Prices are unverified.**

### Cited Findings
- GM Genuine Parts sells keyless-entry fobs that require dealer programming. This is an example listing, not the Silverado passive fob. — [GM Parts: keyless entry remote key fob 22881477](https://parts.gmparts.com/product/gm-genuine-parts-keyless-entry-remote-key-fob-(programming-required)-22881477)
- Chevrolet Accessories lists "Front and Rear Door Handles in Black," part **84713668**. The search snippet did not show whether it includes passive-entry switches. — [Chevrolet Accessories 84713668](https://accessories.chevrolet.com/product/front-and-rear-door-handles-in-black-84713668)
- A GM keyless entry keypad, part **84945062**, is sold as a Silverado 1500 accessory. It is an alternative to passive entry, and its fitment on the Custom was not verified. — [AmericanTrucks 84945062](https://www.americantrucks.com/gm-silverado1500-keyless-entry-keypad-84945062.html)

### Gaps
- No verified prices for passive-entry handles (13526766, 13526767, 13561494, 84484423/24, 84807766/68), the passive fob, the LF antennas, or a BCM. Pull these from gmpartsdirect.com or gmpartsgiant.com by VIN once those sites are reachable.
- Whether the 84945062 keypad is plug-and-play on a 2026 Custom, or needs SPS2 programming, is unverified. A keypad could be a non-passive alternative worth a separate check.
