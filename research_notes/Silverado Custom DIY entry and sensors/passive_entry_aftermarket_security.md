# Aftermarket / Universal Passive (Proximity or Touch-to-Unlock) Entry for a 2026 Silverado 1500 Custom: Paths, Security, Owner Experience

Research method note: Every finding comes from web search result summaries. Direct page fetches of fortin.ca, compustar.com and americantrucks.com failed because this session's network does not allow those hosts. A paid scraping fallback was blocked by permissions. So the manufacturer fit guides (Fortin vehicle search, iDatalink/Compustar weblink) could NOT be opened directly. Treat any 2025/2026 compatibility claim below as **unverified** unless it says otherwise.

## 1. How the factory system works and what a Custom lacks (context for the aftermarket paths)

### Takeaway
GM's factory "Keyless Open" unlocks a door when the fob is within about 3 ft and the handle button is pressed. It needs door-handle request switches/antennas plus BCM support. No source found confirms the Custom trim has this hardware. Searches found no aftermarket touch-sensor door handle for the T1XX truck and no documented GM-truck passive-entry retrofit.

### Cited Findings
- Chevrolet says Keyless Open/Keyless Start works only when the key fob is within about three feet of the vehicle. — [Chevrolet Support: Keyless Open & Start](https://www.chevrolet.com/support/vehicle/security/keyless-open-start); see also [How to operate Keyless Open](https://www.chevrolet.com/support/vehicle/security/how-to-operate-keyless-open)
- A dealer listing for a 2026 Silverado RST shows "Keyless Open and Start" and push-button start inside the RST "All Star Premium" package. That suggests the feature is tied to a trim or package on 2026 trucks. No source found shows it on the Custom. — [Walser dealer listing, 2026 Silverado 1500 RST](https://www.walser.com/inventory/new-2026-chevrolet-silverado-1500-rst-four-wheel-drive-crew-cab-1gcukeel2tz432245/)
- The 2026 Silverado 9C1 (police) spec guide lists Keyless Open and Start with two RKE transmitters under push-button start. This confirms the 2026 T1XX has the feature as an option on some configurations. — [GM Upfitter 2026 Silverado 9C1 Specification Guide (Apr 2026, PDF)](https://www.gmupfitter.com/wp-content/uploads/2026/04/2026-Silverado-9C1-Specification-Guide-041426.pdf)
- GM Authority (July 2026) reports that GM dropped the keyless lock/unlock buttons on the rear doors starting with the 2022 model year as a cost cut. The 2027 Silverado/Sierra 1500 brings back buttons on all four doors. So a 2026 truck with Keyless Open has handle buttons on the front doors only. — [GM Authority, Jul 2026](https://gmauthority.com/blog/2026/07/2027-chevy-silverado-gmc-sierra-return-lock-unlock-buttons-on-all-four-doors/)
- Factory passive features are configured at Settings > Vehicle > Remote Lock, Unlock, Start > Passive Door Unlock (Off/On). — [Chevrolet Support: Keyless Open and Keyless Start](https://www.chevrolet.com/support/vehicle/security/keyless-open-and-keyless-start)
- A 2026 GM bulletin notes that with Passive Door Unlock set to "Off" or "Driver Door Only", the rear passive exterior switch will not open the rear cargo door. The fix is "All Doors". This shows the setting exists on current GM vehicles. — [NHTSA-hosted GM TSB MC-11028948 (2026, PDF)](https://static.nhtsa.gov/odi/tsbs/2026/MC-11028948-0001.pdf)
- A 2020 GM bulletin describes Passive Door Unlock as a center-stack personalization feature that applies to ALL fobs. This is an older Global A-era document and may not apply. — [NHTSA-hosted GM TSB MC-10171887 (2020, PDF)](https://static.nhtsa.gov/odi/tsbs/2020/MC-10171887-9999.pdf)
- A 2023 Silverado 1500 quick-start guide says that if Passive Locking is on, all doors lock automatically after a short delay. — [2023 Silverado Quick Start (PDF)](https://www.autooutlet.cz/wp-content/uploads/2023/10/23-sivlerado-quickstart-en-1.pdf)
- How OEM passive entry works in general, using Ford's design as the example: when the BCM detects a touch on a handle sensor, it fires the low-frequency (LF) antenna in that handle to find the fob. This is why handle hardware plus LF antennas plus BCM/receiver support are all required. — [F-150 Lightning Forum explanation (anecdotal)](https://www.f150lightningforum.com/forum/goto/post?id=318849); general PKE architecture: [HELLA Tech World: How Keyless Go works](https://www.hella.com/techworld/us/technical/car-electronics-and-electrics/keyless-go/)
- The only GM passive-entry retrofit thread found (2019 Sierra/Yukon) ended with no confirmed success. A member pointed out the platforms differ and offered a VIN lookup. — [TahoeYukonForum "Passive Keyless Entry/Open addition" (anecdotal, 2019–2020, older generation)](https://www.tahoeyukonforum.com/goto/post?id=1435174)
- Detailed passive-entry retrofits are documented for Ram, not GM. They need passive-specific handle caps, door harnesses, a rear bumper antenna and BCM configuration, and Ram's procedure does not carry over to GM. — [5thGenRams "Adding passive entry how-to" (anecdotal, Ram)](https://5thgenrams.com/community/threads/adding-passive-entry-how-to.22274/post-310541)

### Inferences
- A true "touch-the-handle" retrofit on a Custom would mean the OEM route: passive handles with request switches, LF antennas, the matching BCM/receiver configuration and dealer programming. No aftermarket product replicates this on the T1XX. The OEM route is not documented anywhere for GM trucks.
- Because GM removed the rear-door buttons for 2022–2026, even a factory-equipped 2026 truck only has front-door handle buttons.

### Gaps
- No source found confirming whether the 2026 Custom is key-turn or push-button start, or whether it has any passive-entry antennas or handle-switch wiring. The order guide or VIN build sheet (RPO codes) is needed. Another researcher likely covers this.
- No aftermarket capacitive touch-sensor door handle or add-on for the T1XX Silverado was found in any search.

## 2. Aftermarket remote start/security systems with proximity unlock (Compustar/Firstech, Fortin, Viper/Directed, iDatalink)

### Takeaway
The closest aftermarket "walk-up unlock" is a Compustar/Firstech 2-way system with a PRO R5 or PRO T13 remote. It unlocks automatically when the remote comes within about 3–6 ft. It does this through the truck's data bus with a vehicle-specific interface/T-harness, not through the door handle. Coverage for 2025/2026 Silverado 1500 was **not confirmed** for any brand. Fortin's documented Silverado 1500 coverage ends at 2022–2024 push-to-start, and key-turn kits found end around 2023.

### Cited Findings
**Compustar / Firstech (proximity unlock)**
- Compustar says its next-generation PRO 2-way remotes have built-in proximity sensors. These "automatically unlock the doors when you come within 3–6 feet of your vehicle." — [Compustar PRO R5 w/ LTE product page](https://compustar.com/remotes/pro-r5-w-lte)
- Compustar's blog says proximity unlock is available only on the PRO T13 and PRO R5 remotes. A retailer listing for the Firstech/Compustar 1-way EZGO II remote also advertises proximity unlock, so the "only" claim may be out of date (source conflict). — [Compustar blog: Top 5 PRO R5 features](https://www.compustar.com/blog/top-5-compustar-pro-r5-features/); conflicting: [Abt: Firstech/Compustar EZGO II 1-way](https://www.abt.com/Firstech-Compustar-1-Way-EZGO-II-Remote-Kit-RFEZGOII/p/210918.html)
- The PRO R5 kits ship with the ANT-2WSF 2-way antenna, which is listed as supporting proximity unlock. — [Compustar PRO R5 w/ LTE](https://www.compustar.com/remotes/pro-r5-w-lte/?sid=30)
- A customer review (anecdotal) says the PRO R5 auto-locks and notifies the remote when you walk away with it. This is the "passive arming" behavior. — [Compustar PRO R5 page, customer review](https://compustar.com/remotes/pro-r5-w-lte)
- DroneMobile (LTE module, e.g., X1MAX-LTE) adds phone lock/unlock from anywhere with cell coverage and needs a DroneMobile subscription. — [DroneMobile app (Apple App Store)](https://apps.apple.com/us/app/id380549030); [Eastcar Audio: Firstech Drone X1-MAX-LTE](https://eastcaraudio.net/products/firstech-drone-x1-max-lte-add-smartphone-control-and-gps-tracking-to-a-compatible-remote-start-and-security-system)
- The X1-MAX includes a Bluetooth 4.2 radio for control without cell coverage. No source confirms that DroneMobile or X1-MAX does automatic phone-as-key proximity unlock. — [BestCarAudio: DroneMobile X1-MAX spotlight](https://www.bestcaraudio.com/product-spotlight-dronemobile-x1-max/)
- iDataStart ADS-THR-GM14 is a factory-fit T-harness for "select GM push-to-start 2020 and up," listed at $210.00. — [Creative Audio: ADS-THR-GM14](https://creativeaudio.net/ads-thr-gm14/); [Abt: Firstech iDataStart T-Harness ADSTHRGM14](https://www.abt.com/Firstech-iDataStart-T-Harness-for-Select-GM-PTS-Models-2020-and-Up-ADSTHRGM14/p/208961.html)
- ADS-THR-GM12 is listed for select 2010+ GM vehicles with flip or standard keys, and ADS-THR-GM10 (Best Buy) for select GM vehicles at $59.99. Neither listing names a 2025/2026 Silverado. — [eBay: ADS-THR-GM12](https://www.ebay.com/itm/383891308166); [Best Buy: iDataStart T-harness GM](https://www.bestbuy.com/product/compustar-idatastart-t-harness-for-select-chevrolet-gmc-and-buick-vehicles-black/J3P5Z3C387)
- Example controller pricing: Compustar CS925-S 1-way at $99.99 (sale; list $279.99). CS925-S + BLADE-AL bundle at $129.95 on eBay. — [Creative Audio CS925-S](https://creativeaudio.net/cs925-s/); [eBay CS925-S + BLADE-AL](https://www.ebay.com/itm/267043772901)
- HRN-RR-GM harnesses are radio-replacement harnesses, not remote-start harnesses, so they are not relevant here. — [Best Buy Canada: HRN-RR-GM4](https://www.bestbuy.ca/en-ca/product/idatalink-maestro-hrn-rr-gm4-plug-and-play-t-harness-for-select-chevrolet-gmc-vehicles/18248137)

**Fortin (EVO-X-ONE / THAR-X-GM8)**
- Fortin publishes an installation guide for the Chevrolet Silverado 1500 **2022–2024 Push-to-start** using the THAR-GM8 / THAR-X-GM8 harness (revised Mar 2025). Options are programmed with the FlashLink updater. — [Fortin REGTHARGM8 guide, Silverado 1500 2022–2024 PTS (PDF)](https://cdn02.fortin.ca/download/118761/REGTHARGM8_Chevrolet_Silverado%201500_2022-2024_Push-to-start_B_118761.pdf)
- A retailer's EVO-X-ONE fit list shows Silverado 1500 PTS 2022–2024 and Sierra 1500 PTS 2022–2025 (EVO-X-GM8 combo). It shows no 2025/2026 Silverado. — [Singh Electronics: Fortin EVO-X-ONE GM8 combo](https://shop.singhelectronics.ca/fortin-evo-x-one-gm8-module-t-harness-combo-for-select-buick-cadillac-chevrolet-and-gmc-vehicles); [Fortin product page EVO-X-GM8](https://fortin.ca/en/products/evo-rs-t-harness-included-kits/EVO-X-GM8)
- A Fortin Q&A (25/08/2025) asks whether THAR-X-GM8 works on a 2024 Silverado 2500/3500 that is push-start but lacks the driver-door smart-key function. The answer was not visible. — [Fortin EVO-X-ONE vehicle page / Q&A (search snippet)](https://fortin.ca/en/vehicles/Chevrolet/silverado-1500/2023-diesel%20push-to-start/compatibility/evo-x-gm8)
- Fortin standard-key GM kits (EVO-GMT3, EVO-GMT7 + FlashLink) exist, but the listings found do not state 2025/2026 Silverado years. — [Aztek: EVO-GMT3](https://www.aztekcomputers.com/evo-gmt3-module-t-harness-for-silverado-sierra-fortin/p); [Best Buy Canada: EVO-GMT7](https://www.bestbuy.ca/en-ca/product/fortin-evo-gmt7-all-in-one-remote-start-interface-kit-w-t-harness-flash-link-updater-bundle-standard-key-solution-for-select-gm-vehicles/19647198)

**Other plug-and-play kits (key-turn)**
- Start-X kit: 2014 1500 and 2015–2023 1500/2500/3500 with key-blade start. MPC plug-and-play: 2015–2023 Silverado/Sierra. Neither lists 2024–2026. — [Best Buy: Start-X 2014–2023 Silverado/Sierra](https://www.bestbuy.com/product/start-x-remote-start-system-for-select-2014-2023-chevrolet-silverado-and-gmc-sierra-trucks-black/J3GWYKVQ97); [Best Buy: MPC 2015–2023](https://www.bestbuy.com/product/mpc-remote-start-kit-for-silverado-sierra-1500-2500-3500-2015-2023--plug-and-play-black/J39Q4WF5VC)
- American Trucks sells a "factory OEM GM remote start upgrade" for the Silverado 1500 (2022+ listing, part G-KITRSTRT-4B-22TK) and aftermarket kits (KL-RSGM4, RSGM7NP) listed for 2019–2024. The pages could not be opened to confirm 2026 fitment. — [American Trucks OEM GM remote start upgrade](https://www.americantrucks.com/infotainment-silverado1500-factory-oem-gm-remote-start-upgrade-g-kitrstrt-4b-22tk.html); [American Trucks KL-RSGM4](https://www.americantrucks.com/silverado1500-remote-start-kl-rsgm4.html)
- The closest documented newer-truck install is a Compustar CM900 with a blade cartridge on a 2021 Silverado 3500 (forum pictorial, Nov 2024). — [the12volt.com install pictorial (anecdotal)](https://www.the12volt.com/INSTALLBAY/forum_posts.asp?tid=148215)

**Viper / Directed**
- Directed's older 2102T "Passive Keyless Entry System" uses an RFID tag with rolling code and "Acute Perimeter Sensing." Its manual says it must be installed by an authorized dealer only. This is a legacy product with no evidence of T1XX/2026 support. — [Walmart: Directed 2102T](https://www.walmart.com/ip/Directed-2102T-Passive-Keyless-Entry-System/31289044); [Directed 2102T installation manual](https://manualmachine.com/directedelectronics/2102t/21650784-installation-manual); [Viper AU: 2102T guide](https://support.vipersecurity.com.au/support/solutions/articles/154000235290-viper-2102t-a-guide)
- No source was found for a current Viper/Directed DS4/SmartStart passive (proximity) unlock feature with 2026 Silverado fitment.

### Inferences
- The realistic aftermarket "walk-up unlock" is RF-proximity auto-unlock (Compustar PRO R5/T13) with lock/unlock sent over the GM data bus by an iDataStart/Fortin interface. This is not touch-to-unlock: doors unlock as you approach, whichever door you go to.
- For a key-turn Custom, a key-blade/standard-key T-harness plus a bypass would be needed. For a push-start truck, a PTS harness (ADS-THR-GM14 or THAR-X-GM8) is needed. Both 2026 fitments are **unverified**. Check the iDatalink/Compustar weblink, the Fortin vehicle search, or a local authorized installer by VIN.
- Rough parts cost from the prices found: controller $100–$280, plus PRO R5 remote kit (price not found), plus T-harness $60–$210, plus optional DroneMobile LTE with subscription. The shop install price in Southern California was not found.

### Gaps
- The iDatalink/Compustar and Fortin fit guides for model year 2026 could not be opened (hosts blocked). Whether 2026 is supported, and whether lock/unlock works over the bus on a 2026 VIP truck, is unverified.
- No price was found for the PRO R5 / PRO T13 remote kits.
- No SoCal shop install pricing was found.
- No source was found for Mobilisight or Directed "Digital Key" proximity unlock on GM trucks.

## 3. Universal / Bluetooth phone-proximity and generic PKE kits

### Takeaway
Universal PKE and Bluetooth "auto-unlock when phone is near" kits (Amazon/Walmart/AliExpress) exist. They normally wire to lock/unlock trigger wires or actuators and are generic or "some adaptation required." Searches found no source showing one working on a CAN-bus GM T1XX truck. The documented forum experience is that CAN-integrated PKE add-ons can conflict with bus messages.

### Cited Findings
- A SPY-branded Bluetooth system uses an in-car control box plus a phone app and can auto-unlock when the phone comes in range. The vendor claims about 50 m Bluetooth range. Another listing says sensing distance is about 10 m. — Search-result product listings: [Walmart smartphone central locking kit](https://www.walmart.com/ip/Auto-Central-Locking-Kit-Smartphone-Remote-Control-One-Key-Engine-Start-Button/1847597979); [Sonic Electronix listing](https://www.sonicelectronix.com/viewitem.php?id=112409)
- Generic listings note "Fits Universal; Some Adaptation May Be Required" and that some functions need you to "connect the trunk drive motor." A PKE/remote-start listing says "Professional Installation Needed." — [Walmart PKE engine start alarm kit](https://www.walmart.com/ip/Car-Control-PKE-Engine-Start-Alarm-System-Button-Remote-Engine-Starter-Kit/15515559121); [Walmart keyless entry kit](https://www.walmart.com/ip/Car-Keyless-Entry-System-Kit-Remote-Start-System-Kits-for-Auto-Door-Lock-Keyless-Entry-System-12V-Manual-Vehicles-Only/3678818906)
- A BMW owner who installed an aftermarket PKE found the features coded but not working, and suspected interference with CAN-bus messages. He called the install "pretty difficult" (anecdotal, different make). — [G42 Bimmerpost thread](https://g42.bimmerpost.com/forums/showthread.php?p=31163491)
- Generic UAT/UAM "remote keyless entry" kits (AUTKL400/AUTKL600) are basic RKE add-ons, not passive entry. — [American Trucks UAT AUTKL400](https://americantrucks.com/uat-remote-control-keyless-entry-system-4-channel-autkl400.html)
- GM's guidance on aftermarket devices (bulletin series) warns that devices on the data link connector or bus can cause CAN errors and erratic module behavior. The exact wording could not be verified from the search snippet. — reported in search summary; the specific GM bulletin URL was not confirmed (see Gaps).

### Inferences
- On the T1XX, door locks are driven by the BCM, so a universal kit cannot simply be wired to "the lock wire" like 1990s trucks. It would need to trigger lock/unlock through a data interface (iDatalink/Fortin) or by tapping a spare factory fob. Both add cost, and the fob tap adds security exposure. This is an engineering inference; no T1XX-specific source was found.
- Cheap universal Bluetooth auto-unlock modules with long ranges (10–50 m) can unlock the truck while the owner is still far away. That is a security downgrade compared with GM's 3 ft Keyless Open zone.

### Gaps
- No source was found documenting a successful universal PKE/Bluetooth proximity install on a 2019–2026 Silverado.
- The GM aftermarket-device bulletin number and URL were not confirmed.

## 4. Security: relay attacks, mitigations, theft context (SoCal) and GM-specific issues

### Takeaway
Any passive or proximity unlock (factory or aftermarket) raises relay-attack exposure. GM full-size trucks are named in a 2025 class action over keyless theft. The Silverado 1500 was the #3 most-stolen vehicle in the US in 2024, and California has a high theft rate. Mitigations include Faraday pouches, turning off passive unlock in settings, and keeping the proximity range short.

### Cited Findings
- Relay attacks extend the fob signal so the car "thinks" the fob is near. Makers limit the passive range to about 2 m. — [Motor1: How keyless car theft works](https://motor1.com/features/813405/how-keyless-car-theft-works/); [BGR: keyless entry theft trick](https://www.bgr.com/2312617/drivers-keyless-entry-vulnerable-car-theft-trick/)
- A 2025 class action alleges keyless-theft vulnerability in Chevrolet Tahoe, Suburban, **Silverado**, GMC Yukon/Yukon XL/Sierra and Cadillac Escalade/ESV built from 2010 to present. It alleges GM issued no recall or remedy. These are allegations, and the outcome is unknown. — [Carscoops, Jun 2025](https://www.carscoops.com/2025/06/carscoops-com-gm-keyless-truck-theft-lawsuit-faraday/)
- Faraday pouches block fob communication. Police recommend them. Test one by walking up to the car with the fob in the pouch. A pouch does not stop non-relay theft methods. — [Fast Company](https://www.fastcompany.com/91126622/how-to-protect-your-keyless-car-from-theft); [Edmunds: protect from keyless entry hacking](https://www.edmunds.com/car-technology/how-to-protect-your-car-from-keyless-entry-hacking.html)
- Some makers (Toyota, Lexus, Subaru, Mercedes, Ford) offer fob sleep mode or a way to disable passive entry. No source confirmed a fob sleep mode for GM trucks. — [NBC New York](https://www.nbcnewyork.com/news/national-international/how-to-protect-your-car-from-the-growing-risk-of-keyless-vehicle-thefts/5418222/?amp=1); [Fox News](https://www.foxnews.com/tech/keyless-car-theft-rise-how-protect-yourself.amp)
- On GM trucks, Passive Door Unlock can be set Off in Settings > Vehicle > Remote Lock, Unlock, Start. — [Chevrolet Support](https://www.chevrolet.com/support/vehicle/security/keyless-open-and-keyless-start)
- Recent reporting (Sept 2026) on how thieves "quietly unlock cars without keys." — [WRDW "What the Tech", Sep 10 2026](https://www.wrdw.com/2026/09/10/what-tech-how-thieves-quietly-unlock-cars-without-keys/)
- NICB 2024: the Chevrolet Silverado 1500 was the #3 most-stolen vehicle nationally with 21,666 thefts, behind the Hyundai Elantra (31,712) and Sonata (26,720). Total US thefts were 850,708 in 2024, down from 1,020,729 in 2023. — [Insurance Journal, Mar 2025](https://www.insurancejournal.com/news/national/2025/03/20/816284.htm); [Claims Journal, Mar 2025](https://amp.claimsjournal.com/news/national/2025/03/27/329706.htm); [NICB](https://nicb.org/node/98452)
- California theft rate in 2024 was 463.2 per 100,000 residents, among the highest of any state. — [Claims Journal, Mar 2025](https://amp.claimsjournal.com/news/national/2025/03/27/329706.htm)
- One outlet calls the "2025 Chevy Silverado" the most-stolen truck. This conflicts in framing with the NICB model-level data and is less authoritative. — [AOL: 10 most stolen cars](https://www.aol.com/news/10-most-stolen-cars-us-121511121.html)

### Inferences
- Adding a 3–6 ft RF proximity unlock (Compustar PRO R5) adds a second relayable passive channel on top of any factory one. Aftermarket remotes' resistance to relay attacks is not documented in the sources found, so treat it as an unknown.
- An aftermarket remote start/alarm with a data-bus interface and LTE tracking (DroneMobile GPS) can partly offset the theft risk, for example with alerts and tracking. No source quantifies that effect.

### Gaps
- No California- or Orange County-specific Silverado theft count was found. No 2025 NICB "Hot Wheels" figures were found.
- No independent test of relay-attack resistance for Compustar/Fortin proximity features was found.
- Whether GM 2026 fobs have a motion-sensing sleep mode was not confirmed.

## 5. Warranty, insurance and electrical-risk considerations

### Takeaway
Under Magnuson-Moss, GM cannot deny warranty coverage just because an aftermarket remote start or proximity system is installed. GM must show the device caused or contributed to the failure. GM bulletins do document BCM, CAN and remote-start problems on recent Silverados, so a badly installed bus device is a real risk.

### Cited Findings
- Magnuson-Moss (15 U.S.C. 2302(c)) bars tying warranty coverage to branded parts unless they are provided free. The protection does not cover damage the aftermarket part actually caused. — [FTC Magnuson-Moss interpretations FR notice (2015, PDF)](https://www.ftc.gov/system/files/documents/federal_register_notices/2015/05/150522mag-mossfrn.pdf); [Auto Care Association: MMWA](https://www.autocare.org/government-affairs/issues/magnuson-moss-warranty-act/)
- The automaker carries the burden of showing the modification contributed to the failure (secondary sources). — [American Trucks tech guide: Magnuson-Moss explained](https://www.americantrucks.com/magnuson-moss-warranty-act-explained-at-tech-guides.html); [Capital One: Magnuson-Moss for cars](https://www.capitalone.com/cars/learn/managing-your-money-wisely/what-is-the-magnusonmoss-warranty-act-for-cars/1578)
- A March 2023 GM bulletin ties stalls after remote start, and dead batteries on 2023 Silverado/Sierra, to a BCM messaging issue. The fix is a BCM reprogram. — [NHTSA-hosted GM TSB MC-10232474 (2023, PDF)](https://static.nhtsa.gov/odi/tsbs/2023/MC-10232474-0001.pdf)
- A June 2024 bulletin lists the 2024 Silverado 1500 for faults caused by a CAN Bus 2 issue, a failed OTA update, or a voltage spike. — [NHTSA-hosted GM TSB (2024, PDF)](https://static.nhtsa.gov/odi/tsbs/2024/MC-11006490-0001.pdf) (search summary; the exact bulletin-to-URL match was not confirmed)

### Inferences
- Insurance: no source was found on how insurers treat aftermarket proximity-unlock or remote-start modules. Owners should tell their insurer and ask about anti-theft discounts. This is unverified.
- Electrical risk is highest with universal kits that splice into wiring or add improperly terminated CAN connections. Vehicle-specific T-harness kits (iDatalink/Fortin) reduce splicing.

### Gaps
- No insurer-specific guidance (California) on aftermarket passive entry or remote-start modules was found.
- No GM statement on aftermarket remote-start interaction with 2025–2026 OTA updates or VIP security gateways was found.

## 6. Owner experience (all anecdotal)

### Takeaway
Very little first-hand evidence exists for aftermarket proximity entry on 2023–2026 VIP Silverados. Most documented installs are on 2014–2021 trucks or are push-to-start remote start without passive entry. No Reddit or SilveradoSierra.com thread confirming aftermarket passive or proximity unlock on a 2025/2026 Custom was found.

### Cited Findings
- 2021 Silverado 3500 (gas, auto): a Compustar CM900 blade-cartridge remote start install, pictorial posted Nov 2024 (anecdotal; pre-2022 platform revision). — [the12volt.com](https://www.the12volt.com/INSTALLBAY/forum_posts.asp?tid=148215)
- EVO-ONE + THAR-GM7 on a 2014 Silverado: the owner reported no LED on the module with the key on, an install/configuration problem (anecdotal; old generation). — [Fortin Q&A EVO-ONE (search snippet)](https://fortin.ca/en/qa/Chevrolet/tag/EVO-ONE)
- Tahoe/Yukon forum "Remote Start Troubleshooting – SOLVED" thread (GM full-size; anecdotal; details not retrieved). — [TahoeYukonForum](https://www.tahoeyukonforum.com/goto/post?id=1932887)
- GM passive-entry retrofit inquiry (2019 Sierra/Yukon): no confirmed success reported (anecdotal). — [TahoeYukonForum](https://www.tahoeyukonforum.com/goto/post?id=1435174)
- BMW aftermarket PKE: coded but not working, suspected CAN interference (anecdotal; different make). — [Bimmerpost](https://g42.bimmerpost.com/forums/showthread.php?p=31163491)

### Inferences
- The common failure modes from these reports are wrong harness or firmware for the exact ignition type, modules that don't power up or aren't configured, and CAN-bus conflicts. Flash the module with FlashLink or weblink before install, and confirm the ignition type (key-turn vs PTS) by VIN.

### Gaps
- No Reddit r/Silverado, r/CarAV or r/remotestart threads or YouTube install videos for 2025/2026 Silverado proximity unlock were surfaced in searches.
