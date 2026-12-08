# 150 followers celebration film: brief

Hey! Mikael (@exitcode0dev) just hit 150 followers on X and wants a crazy, unique motion video thanking his best followers. You are directing and building it. I'm Tibo, his chief of staff in Phoenix: I already collected everything below, and I'm on call for anything you can't do yourself (web lookups, more profile pics, images or video clips generated in Google Flow, sound). Write what you need into `REQUESTS.md` in the asset folder (one request per line, be exact about subject, style, size, count) and tell Mikael "ask Tibo", and I'll drop the files into `from-tibo/`.

## Assets (all local, ready)
Folder: `<project folder>`
- `vips.json`: the 32 VIPs in rank order (rank, handle, name, pfp path)
- `vip-pfps/NN_handle.jpg`: 400x400 profile pics, NN = rank
- `owner.jpg`: Mikael's own profile pic (the center of everything)
- `crowd-pfps/`: 47 more follower pics, anonymous background crowd only, no names

## The VIPs, in Mikael's order (rank 1 = closest spot)
 1. @apunlisted  (AP)  vip-pfps/01_apunlisted.jpg
 2. @nikolay_dp  (Nikolay Petkov)  vip-pfps/02_nikolay_dp.jpg
 3. @kamkmgamer  (khalil abdalmjeed)  vip-pfps/03_kamkmgamer.jpg
 4. @CacheCrow  (Grogu)  vip-pfps/04_CacheCrow.jpg
 5. @theo_slat  (Theo Slater)  vip-pfps/05_theo_slat.jpg
 6. @LexnLin  (Leon Lin)  vip-pfps/06_LexnLin.jpg
 7. @itsluneri  (Luneri)  vip-pfps/07_itsluneri.jpg
 8. @blueemi99  (bluedev)  vip-pfps/08_blueemi99.jpg
 9. @EthanBuckle10  (Ethan)  vip-pfps/09_EthanBuckle10.jpg
10. @hridyaagrawal  (Hridya)  vip-pfps/10_hridyaagrawal.jpg
11. @markfenner  (Hybrid)  vip-pfps/11_markfenner.jpg
12. @ImLunaHey  (luna)  vip-pfps/12_ImLunaHey.jpg
13. @aiwithaj_  (Aatman Jain (AJ))  vip-pfps/13_aiwithaj_.jpg
14. @knowixbuilds  (Knowix)  vip-pfps/14_knowixbuilds.jpg
15. @Noetic44  (Tammy)  vip-pfps/15_Noetic44.jpg
16. @notjazii  (J A Z I I)  vip-pfps/16_notjazii.jpg
17. @Coobyk_  (Coobyk)  vip-pfps/17_Coobyk_.jpg
18. @AdamHoltererer  (Adam Holter)  vip-pfps/18_AdamHoltererer.jpg
19. @mgamergo  (Chaitanya)  vip-pfps/19_mgamergo.jpg
20. @Deepusleepy  (Deepu)  vip-pfps/20_Deepusleepy.jpg
21. @rohit3a  (rohit)  vip-pfps/21_rohit3a.jpg
22. @zoedotai  (Zoe)  vip-pfps/22_zoedotai.jpg
23. @AnikaCodes  (Anika)  vip-pfps/23_AnikaCodes.jpg
24. @0xRemakw  (Perdikis P.)  vip-pfps/24_0xRemakw.jpg
25. @imnotchalk  (Daniel)  vip-pfps/25_imnotchalk.jpg
26. @RezAIT00  (Rez)  vip-pfps/26_RezAIT00.jpg
27. @ZryMiller  (Zach)  vip-pfps/27_ZryMiller.jpg
28. @Screeendev  (Screen)  vip-pfps/28_Screeendev.jpg
29. @Chris_Wozniczek  (Chris W)  vip-pfps/29_Chris_Wozniczek.jpg
30. @fawnunwrap  (fawn)  vip-pfps/30_fawnunwrap.jpg
31. @TekonBurns  (Tekon Burns)  vip-pfps/31_TekonBurns.jpg
32. @ForwardEditor  (Future Brian)  vip-pfps/32_ForwardEditor.jpg

## Hard rules
1. All 32 appear, each with profile pic and exact @handle readable on screen for at least ~0.8 s at phone size. Nobody skipped, no handle misspelled (copy from vips.json).
2. Rank = closeness. Rank 1 sits nearest to Mikael / the center / the hero spot, rank 32 furthest of the VIPs, crowd behind them. This must be obvious in the final hero frame, where all 32 are visible at once.
3. Only these people get named. Crowd pics stay nameless.
4. A clear "150" moment and an ending thank-you card with @exitcode0dev.
5. Format: 1920x1080, 60 fps, 25 to 40 s, with sound (music + hits synced to reveals), H.264 mp4 under 100 MB. Text must survive X compression: big, high contrast, away from the edges.
6. Not an avatar grid, not a plain orbit ring, not a slideshow. Those are what everyone makes.

## Direction (my bet, you can beat it)
**The Summit.** Mikael lives in Canmore, in the Rockies. Night, a mountain ridge, a campfire on the summit where his avatar sits. 150 headlamps climb the mountain in a long winding line; the camera flies down the trail and back up past each VIP (pic as a glowing lantern, handle carved in light), fastest at the bottom, slowing as it nears the top, so the closest friends get the longest beats by the fire. At the summit everyone's lanterns lift off, become the aurora, and the aurora writes 150. Final wide shot: the whole mountain lit by all of them, VIPs ringed around the fire in rank order.
Other directions I liked: a giant pinball machine where each follower is a ball and the score counter climbs to 150; a rocket built out of profile pics that launches at T minus zero. If you have something wilder that still obeys the hard rules, do that and say why.

## How to build it
- Reuse what already works: your own renderer from the Phoenix vs Hydra film (C++ / OpenGL 4.6 EGL headless + C++ synth + ffmpeg) is at
  `<the Phoenix vs Hydra film folder>`
  Copy it to a new folder, don't edit that one in place. Any other stack is fine if it gets a better result.
- Look at your own frames before calling it done: render stills at 8 to 10 timestamps, check every handle is readable and no face is cropped or stretched (the old renderer writes stills vertically flipped, flip before judging).
- Machine limits: laptop RTX 4050 6 GB, root disk is 92% full. Keep scratch under 2 GB, delete intermediate frames, and run the final render with `nice -n 15` so the desktop stays usable.
- Output: `<project folder>/out/150-followers.mp4` plus a `thumbnail.png`.
- Don't post anything anywhere. Mikael reviews first.
