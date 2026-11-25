# TND Edit භාවිතය — මේ computer එකේ

මෙය දැනට භාවිත කළ හැකි development version එකයි. Standalone installer එකක් නොවේ. Project folder එක සහ එහි `.venv` folder එක මකන්න හෝ වෙන තැනකට ගෙනයන්න එපා.

1. Desktop එකේ **TND Edit** shortcut එක double-click කරන්න. එය නැත්නම් project folder එකේ **run.bat** විවෘත කරන්න. App එක English වලින් ආරම්භ වේ; කැමති නම් Sinhala තෝරන්න.
2. **Import video** වලින් තිබෙන video එකක් තෝරන්න. **Import audio** වලින් music/voice එකතු කරන්න. මුල් files වෙනස් කරන්නේ නැහැ.
3. Timeline එකේ clip එක තෝරා yellow line එක අවශ්‍ය තැනට ගෙන **Split** කරන්න. අනවශ්‍ය කොටස තෝරා **Delete** කරන්න. වැරදුණොත් **Undo** කරන්න.
4. කොටසක් පමණක් බලන්න clip එක තෝරා **Select area** භාවිත කරන්න. සීමා හරියට සකසා අවසන් වූ පසුව **Load selected area** ඔබන්න. සම්පූර්ණ composition එක බලන්න **All tracks** සහ **Render preview** භාවිත කරන්න.
5. Original sound නවත්වන්න video clip එක තෝරා **Mute** කරන්න. එහි audio වෙනම edit කරන්න **Voice / Separate source audio** භාවිත කරන්න. මෙය voice සහ music එකිනෙක වෙන් කිරීමක් නොවේ.
6. **Text** වලින් timed text එකතු කරන්න. **Frames & text** වලින් උඩ/යට bars, captions, colors සහ fonts සකසන්න. **Apply changes**, ඉන්පසු **Preview full design** ඔබන්න.
7. **Save project** වලින් `.dyeproj` file එකක් සුරකින්න. නැවත edit කරන්න එය **Open project** වලින් විවෘත කරන්න. Source video/audio files තිබෙන තැනම තබන්න.
8. බලන්න/share කරන්න video file එකක් අවශ්‍ය විට **Export video (MP4)** භාවිත කරන්න. අලුත් filename එකක් තෝරන්න. Project save කිරීමෙන් MP4 එකක් හැදෙන්නේ නැහැ.

මේ laptop එකේ මුලින් 360p/480p preview සහ 720p/30 FPS export භාවිත කරන්න. Render වෙන අතර app එක වසා දමන්න එපා; අවශ්‍ය නම් Cancel භාවිත කරන්න. ලොකු video මුලින් කෙටි කොටසකින් පරීක්ෂා කරන්න. Save project නිතර භාවිත කරන්න.

App update කළාම වසා නැවත shortcut එකෙන් විවෘත කරන්න. Source files සහ projects GitHub වෙත යැවෙන්නේ නැහැ. මේ shortcut එක වෙන computer එකකට copy කිරීමෙන් app එක install වෙන්නේ නැහැ.

යමක් වැඩ නොකළොත් error message එක සහ කළ ක්‍රියාව සටහන් කරන්න. Clean Windows/installer පරීක්ෂාව තවම අවසන් නැති නිසා සියලු computers වල වැඩ කරන බවට තහවුරු කර නැහැ.


## පින්තූරවලින් video එකක් හදන්න

**Import images** ඔබලා PNG/JPG/JPEG/BMP/still WebP පින්තූර තෝරන්න. එකක් මුලින් තත්පර 5 බැගින් timeline එකට එනවා. පින්තූරය තෝරා **Trim start = 0**, **Trim end = අවශ්‍ය තත්පර ගණන**, ඉන්පසු **Apply** කරන්න. Clip split කර ඇත්නම් එහි කාලය Trim end සහ Trim start අතර වෙනසයි. Timeline එකෙන් අනුපිළිවෙළ වෙනස් කරන්න; අවශ්‍ය නම් video clips අතරටත් පින්තූර දාන්න.

**Import audio** වලින් music එකතු කරලා image sequence එක ඉවර වෙන තැනට audio trim කරන්න. **Render preview** වලින් බලලා **Save project** සහ **Export video (MP4)** භාවිත කරන්න. Images තිබෙන මුල් files මකන්න එපා. මේක still images එකින් එක පෙන්වන video එකක්; චරිත චලනය කරන animation එකක් නොවේ.


### Mouse එකෙන් photo එකේ කාලය වෙනස් කරන්න

**Import images** පසුව **Frames per image** සඳහා `1` දුන්නොත් එක් photo එකකට එක frame එකයි. Animation එකට අවශ්‍ය FPS මුලින් තෝරන්න. Photos අවශ්‍ය අනුපිළිවෙළට තබන්න.

**Select area** අක්‍රිය කර **Timeline zoom** වැඩි කරන්න. Photo clip එකේ **දකුණු අග gold handle එක mouse එකෙන් ඇදලා** කෙටි/දිග කරන්න. Release කළාම වෙනස යෙදෙනවා; **Esc** වලින් drag එක අවලංගු කරන්න, **Undo** වලින් කළ වෙනස ආපසු ගන්න. අවම කාලය එක frame එකයි. Drag කරන අතර frames ගණන සහ seconds පෙන්වනවා. Photo එකේ මැදින් ඇද්දොත් අනුපිළිවෙළ වෙනස් වෙනවා. Music/text තමන්ගේ timeline තැනම රැඳෙන නිසා photo කාලයන් සකසා අවසන් වූ පසු ඒවා ගළපන්න.


### වෙන video එකක sound එක පමණක් ගන්න

**Import audio / music** ඔබලා MP4/MOV/MKV/AVI/WebM video එක තෝරන්න. එහි රූප timeline එකට නොදා, sound එක විතරක් audio lane එකට එනවා. Audio clip එක තෝරා trim/split/move/volume වෙනස් කරන්න පුළුවන්. Main **Export video** එකට ඒ හඬත් එකතු වෙනවා. වෙනම audio file එකක් අවශ්‍ය නම් **Export selected audio (WAV)** භාවිත කරන්න. මුල් video එක මකන්න එපා; import කරද්දී project එක එම file එක reference කරනවා. හඬ නැති video එකකින් audio ගන්න බැහැ.
