# İstatistik eki

Eşleştirilmiş bootstrap (10.000 tekrar, aynı sorgular). Fark = ikinci model − birinci model. `*`: %95 aralık sıfırı içermiyor. Çoklu karşılaştırma düzeltmesi yapılmadı.

## gorsel_giyim_ham (n=291)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0,289 | 0,505 | 0,519 | 0,639 |
| hit@10 | 0,570 | 0,821 | 0,835 | 0,911 |
| recall@10 | 0,279 | 0,523 | 0,517 | 0,632 |
| mrr | 0,373 | 0,605 | 0,615 | 0,739 |
| tur | 0,603 | 0,712 | 0,758 | 0,780 |
| renk_palet | 0,604 | 0,627 | 0,623 | 0,635 |
| renk_etiket | 0,478 | 0,559 | 0,578 | 0,627 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | hit@1 | +0,216* | [+0,162; +0,275] |
| FashionCLIP − CLIP | hit@10 | +0,251* | [+0,192; +0,309] |
| FashionCLIP − CLIP | recall@10 | +0,244* | [+0,207; +0,281] |
| FashionCLIP − CLIP | mrr | +0,232* | [+0,187; +0,278] |
| FashionCLIP − CLIP | tur | +0,109* | [+0,086; +0,133] |
| FashionCLIP − CLIP | renk_palet | +0,022* | [+0,016; +0,029] |
| FashionCLIP − CLIP | renk_etiket | +0,081* | [+0,057; +0,106] |
| SigLIP2 − CLIP | hit@1 | +0,230* | [+0,172; +0,292] |
| SigLIP2 − CLIP | hit@10 | +0,265* | [+0,206; +0,323] |
| SigLIP2 − CLIP | recall@10 | +0,238* | [+0,202; +0,273] |
| SigLIP2 − CLIP | mrr | +0,242* | [+0,192; +0,293] |
| SigLIP2 − CLIP | tur | +0,155* | [+0,130; +0,181] |
| SigLIP2 − CLIP | renk_palet | +0,019* | [+0,011; +0,026] |
| SigLIP2 − CLIP | renk_etiket | +0,100* | [+0,073; +0,126] |
| Marqo − CLIP | hit@1 | +0,351* | [+0,289; +0,412] |
| Marqo − CLIP | hit@10 | +0,340* | [+0,282; +0,399] |
| Marqo − CLIP | recall@10 | +0,353* | [+0,315; +0,391] |
| Marqo − CLIP | mrr | +0,366* | [+0,317; +0,415] |
| Marqo − CLIP | tur | +0,177* | [+0,151; +0,203] |
| Marqo − CLIP | renk_palet | +0,031* | [+0,023; +0,039] |
| Marqo − CLIP | renk_etiket | +0,149* | [+0,122; +0,176] |
| SigLIP2 − FashionCLIP | hit@1 | +0,014 | [-0,038; +0,065] |
| SigLIP2 − FashionCLIP | hit@10 | +0,014 | [-0,024; +0,052] |
| SigLIP2 − FashionCLIP | recall@10 | -0,006 | [-0,038; +0,024] |
| SigLIP2 − FashionCLIP | mrr | +0,011 | [-0,030; +0,050] |
| SigLIP2 − FashionCLIP | tur | +0,046* | [+0,027; +0,065] |
| SigLIP2 − FashionCLIP | renk_palet | -0,004 | [-0,010; +0,002] |
| SigLIP2 − FashionCLIP | renk_etiket | +0,019 | [-0,003; +0,040] |
| Marqo − FashionCLIP | hit@1 | +0,134* | [+0,079; +0,189] |
| Marqo − FashionCLIP | hit@10 | +0,089* | [+0,055; +0,127] |
| Marqo − FashionCLIP | recall@10 | +0,109* | [+0,079; +0,139] |
| Marqo − FashionCLIP | mrr | +0,134* | [+0,096; +0,173] |
| Marqo − FashionCLIP | tur | +0,068* | [+0,048; +0,087] |
| Marqo − FashionCLIP | renk_palet | +0,009* | [+0,002; +0,015] |
| Marqo − FashionCLIP | renk_etiket | +0,068* | [+0,046; +0,090] |
| Marqo − SigLIP2 | hit@1 | +0,120* | [+0,072; +0,168] |
| Marqo − SigLIP2 | hit@10 | +0,076* | [+0,045; +0,110] |
| Marqo − SigLIP2 | recall@10 | +0,115* | [+0,086; +0,145] |
| Marqo − SigLIP2 | mrr | +0,123* | [+0,088; +0,160] |
| Marqo − SigLIP2 | tur | +0,022* | [+0,007; +0,038] |
| Marqo − SigLIP2 | renk_palet | +0,012* | [+0,007; +0,017] |
| Marqo − SigLIP2 | renk_etiket | +0,050* | [+0,031; +0,069] |

## gorsel_giyim_filtre (n=291)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0,131 | 0,302 | 0,320 | 0,426 |
| hit@10 | 0,388 | 0,619 | 0,615 | 0,732 |
| recall@10 | 0,289 | 0,505 | 0,492 | 0,628 |
| mrr | 0,208 | 0,402 | 0,406 | 0,522 |
| tur | 0,584 | 0,674 | 0,726 | 0,745 |
| renk_palet | 0,589 | 0,606 | 0,600 | 0,610 |
| renk_etiket | 0,426 | 0,494 | 0,502 | 0,548 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | hit@1 | +0,172* | [+0,124; +0,223] |
| FashionCLIP − CLIP | hit@10 | +0,230* | [+0,172; +0,289] |
| FashionCLIP − CLIP | recall@10 | +0,216* | [+0,166; +0,267] |
| FashionCLIP − CLIP | mrr | +0,194* | [+0,152; +0,237] |
| FashionCLIP − CLIP | tur | +0,089* | [+0,066; +0,113] |
| FashionCLIP − CLIP | renk_palet | +0,017* | [+0,010; +0,023] |
| FashionCLIP − CLIP | renk_etiket | +0,069* | [+0,045; +0,092] |
| SigLIP2 − CLIP | hit@1 | +0,189* | [+0,134; +0,244] |
| SigLIP2 − CLIP | hit@10 | +0,227* | [+0,165; +0,289] |
| SigLIP2 − CLIP | recall@10 | +0,203* | [+0,149; +0,257] |
| SigLIP2 − CLIP | mrr | +0,198* | [+0,151; +0,246] |
| SigLIP2 − CLIP | tur | +0,142* | [+0,118; +0,167] |
| SigLIP2 − CLIP | renk_palet | +0,011* | [+0,003; +0,018] |
| SigLIP2 − CLIP | renk_etiket | +0,076* | [+0,051; +0,101] |
| Marqo − CLIP | hit@1 | +0,296* | [+0,237; +0,354] |
| Marqo − CLIP | hit@10 | +0,344* | [+0,278; +0,409] |
| Marqo − CLIP | recall@10 | +0,340* | [+0,282; +0,398] |
| Marqo − CLIP | mrr | +0,314* | [+0,263; +0,364] |
| Marqo − CLIP | tur | +0,160* | [+0,135; +0,186] |
| Marqo − CLIP | renk_palet | +0,021* | [+0,013; +0,028] |
| Marqo − CLIP | renk_etiket | +0,122* | [+0,096; +0,148] |
| SigLIP2 − FashionCLIP | hit@1 | +0,017 | [-0,031; +0,065] |
| SigLIP2 − FashionCLIP | hit@10 | -0,003 | [-0,045; +0,038] |
| SigLIP2 − FashionCLIP | recall@10 | -0,013 | [-0,054; +0,027] |
| SigLIP2 − FashionCLIP | mrr | +0,004 | [-0,035; +0,043] |
| SigLIP2 − FashionCLIP | tur | +0,053* | [+0,033; +0,073] |
| SigLIP2 − FashionCLIP | renk_palet | -0,006 | [-0,011; +0,000] |
| SigLIP2 − FashionCLIP | renk_etiket | +0,007 | [-0,013; +0,028] |
| Marqo − FashionCLIP | hit@1 | +0,124* | [+0,072; +0,175] |
| Marqo − FashionCLIP | hit@10 | +0,113* | [+0,069; +0,162] |
| Marqo − FashionCLIP | recall@10 | +0,123* | [+0,081; +0,167] |
| Marqo − FashionCLIP | mrr | +0,120* | [+0,081; +0,159] |
| Marqo − FashionCLIP | tur | +0,071* | [+0,053; +0,091] |
| Marqo − FashionCLIP | renk_palet | +0,004 | [-0,001; +0,010] |
| Marqo − FashionCLIP | renk_etiket | +0,054* | [+0,034; +0,073] |
| Marqo − SigLIP2 | hit@1 | +0,107* | [+0,062; +0,151] |
| Marqo − SigLIP2 | hit@10 | +0,117* | [+0,072; +0,162] |
| Marqo − SigLIP2 | recall@10 | +0,136* | [+0,093; +0,180] |
| Marqo − SigLIP2 | mrr | +0,116* | [+0,079; +0,153] |
| Marqo − SigLIP2 | tur | +0,018* | [+0,003; +0,034] |
| Marqo − SigLIP2 | renk_palet | +0,010* | [+0,005; +0,015] |
| Marqo − SigLIP2 | renk_etiket | +0,046* | [+0,028; +0,064] |

## gorsel_giyim_uygulama (n=291)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0,241 | 0,381 | 0,357 | 0,436 |
| hit@10 | 0,450 | 0,632 | 0,643 | 0,729 |
| recall@10 | 0,346 | 0,522 | 0,524 | 0,621 |
| mrr | 0,301 | 0,461 | 0,444 | 0,531 |
| tur | 0,522 | 0,632 | 0,670 | 0,689 |
| renk_palet | 0,730 | 0,727 | 0,726 | 0,727 |
| renk_etiket | 0,437 | 0,470 | 0,474 | 0,509 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | hit@1 | +0,141* | [+0,089; +0,192] |
| FashionCLIP − CLIP | hit@10 | +0,182* | [+0,131; +0,237] |
| FashionCLIP − CLIP | recall@10 | +0,176* | [+0,131; +0,224] |
| FashionCLIP − CLIP | mrr | +0,160* | [+0,117; +0,203] |
| FashionCLIP − CLIP | tur | +0,110* | [+0,088; +0,132] |
| FashionCLIP − CLIP | renk_palet | -0,003 | [-0,007; +0,001] |
| FashionCLIP − CLIP | renk_etiket | +0,033* | [+0,015; +0,053] |
| SigLIP2 − CLIP | hit@1 | +0,117* | [+0,065; +0,168] |
| SigLIP2 − CLIP | hit@10 | +0,192* | [+0,137; +0,247] |
| SigLIP2 − CLIP | recall@10 | +0,178* | [+0,129; +0,227] |
| SigLIP2 − CLIP | mrr | +0,143* | [+0,101; +0,188] |
| SigLIP2 − CLIP | tur | +0,148* | [+0,124; +0,172] |
| SigLIP2 − CLIP | renk_palet | -0,004 | [-0,008; +0,001] |
| SigLIP2 − CLIP | renk_etiket | +0,037* | [+0,017; +0,057] |
| Marqo − CLIP | hit@1 | +0,196* | [+0,141; +0,251] |
| Marqo − CLIP | hit@10 | +0,278* | [+0,220; +0,337] |
| Marqo − CLIP | recall@10 | +0,275* | [+0,223; +0,329] |
| Marqo − CLIP | mrr | +0,230* | [+0,184; +0,277] |
| Marqo − CLIP | tur | +0,167* | [+0,143; +0,191] |
| Marqo − CLIP | renk_palet | -0,003 | [-0,008; +0,002] |
| Marqo − CLIP | renk_etiket | +0,073* | [+0,052; +0,094] |
| SigLIP2 − FashionCLIP | hit@1 | -0,024 | [-0,069; +0,021] |
| SigLIP2 − FashionCLIP | hit@10 | +0,010 | [-0,027; +0,048] |
| SigLIP2 − FashionCLIP | recall@10 | +0,002 | [-0,036; +0,040] |
| SigLIP2 − FashionCLIP | mrr | -0,016 | [-0,048; +0,017] |
| SigLIP2 − FashionCLIP | tur | +0,038* | [+0,020; +0,055] |
| SigLIP2 − FashionCLIP | renk_palet | -0,001 | [-0,004; +0,002] |
| SigLIP2 − FashionCLIP | renk_etiket | +0,004 | [-0,013; +0,019] |
| Marqo − FashionCLIP | hit@1 | +0,055* | [+0,014; +0,100] |
| Marqo − FashionCLIP | hit@10 | +0,096* | [+0,058; +0,134] |
| Marqo − FashionCLIP | recall@10 | +0,099* | [+0,062; +0,136] |
| Marqo − FashionCLIP | mrr | +0,070* | [+0,039; +0,102] |
| Marqo − FashionCLIP | tur | +0,057* | [+0,038; +0,076] |
| Marqo − FashionCLIP | renk_palet | -0,000 | [-0,004; +0,003] |
| Marqo − FashionCLIP | renk_etiket | +0,039* | [+0,023; +0,056] |
| Marqo − SigLIP2 | hit@1 | +0,079* | [+0,041; +0,120] |
| Marqo − SigLIP2 | hit@10 | +0,086* | [+0,048; +0,124] |
| Marqo − SigLIP2 | recall@10 | +0,097* | [+0,060; +0,135] |
| Marqo − SigLIP2 | mrr | +0,086* | [+0,058; +0,116] |
| Marqo − SigLIP2 | tur | +0,019* | [+0,003; +0,035] |
| Marqo − SigLIP2 | renk_palet | +0,001 | [-0,002; +0,004] |
| Marqo − SigLIP2 | renk_etiket | +0,036* | [+0,020; +0,051] |

## gorsel_ayakkabi_ham (n=300)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0,130 | 0,353 | 0,483 | 0,420 |
| hit@10 | 0,350 | 0,703 | 0,847 | 0,820 |
| recall@10 | 0,263 | 0,589 | 0,771 | 0,741 |
| mrr | 0,192 | 0,458 | 0,606 | 0,557 |
| tur | 0,856 | 0,897 | 0,911 | 0,910 |
| renk_palet | 0,659 | 0,639 | 0,611 | 0,620 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | hit@1 | +0,223* | [+0,173; +0,273] |
| FashionCLIP − CLIP | hit@10 | +0,353* | [+0,300; +0,410] |
| FashionCLIP − CLIP | recall@10 | +0,326* | [+0,279; +0,373] |
| FashionCLIP − CLIP | mrr | +0,267* | [+0,226; +0,309] |
| FashionCLIP − CLIP | tur | +0,041* | [+0,027; +0,056] |
| FashionCLIP − CLIP | renk_palet | -0,020* | [-0,027; -0,014] |
| SigLIP2 − CLIP | hit@1 | +0,353* | [+0,300; +0,410] |
| SigLIP2 − CLIP | hit@10 | +0,497* | [+0,440; +0,553] |
| SigLIP2 − CLIP | recall@10 | +0,507* | [+0,458; +0,557] |
| SigLIP2 − CLIP | mrr | +0,414* | [+0,370; +0,459] |
| SigLIP2 − CLIP | tur | +0,055* | [+0,039; +0,072] |
| SigLIP2 − CLIP | renk_palet | -0,049* | [-0,058; -0,040] |
| Marqo − CLIP | hit@1 | +0,290* | [+0,240; +0,343] |
| Marqo − CLIP | hit@10 | +0,470* | [+0,413; +0,527] |
| Marqo − CLIP | recall@10 | +0,478* | [+0,427; +0,529] |
| Marqo − CLIP | mrr | +0,366* | [+0,323; +0,411] |
| Marqo − CLIP | tur | +0,054* | [+0,039; +0,070] |
| Marqo − CLIP | renk_palet | -0,039* | [-0,048; -0,031] |
| SigLIP2 − FashionCLIP | hit@1 | +0,130* | [+0,080; +0,180] |
| SigLIP2 − FashionCLIP | hit@10 | +0,143* | [+0,097; +0,190] |
| SigLIP2 − FashionCLIP | recall@10 | +0,182* | [+0,137; +0,228] |
| SigLIP2 − FashionCLIP | mrr | +0,147* | [+0,107; +0,187] |
| SigLIP2 − FashionCLIP | tur | +0,014* | [+0,002; +0,026] |
| SigLIP2 − FashionCLIP | renk_palet | -0,028* | [-0,035; -0,022] |
| Marqo − FashionCLIP | hit@1 | +0,067* | [+0,017; +0,117] |
| Marqo − FashionCLIP | hit@10 | +0,117* | [+0,073; +0,160] |
| Marqo − FashionCLIP | recall@10 | +0,152* | [+0,112; +0,194] |
| Marqo − FashionCLIP | mrr | +0,099* | [+0,063; +0,136] |
| Marqo − FashionCLIP | tur | +0,013* | [+0,003; +0,023] |
| Marqo − FashionCLIP | renk_palet | -0,019* | [-0,025; -0,013] |
| Marqo − SigLIP2 | hit@1 | -0,063* | [-0,107; -0,020] |
| Marqo − SigLIP2 | hit@10 | -0,027 | [-0,060; +0,003] |
| Marqo − SigLIP2 | recall@10 | -0,030 | [-0,063; +0,003] |
| Marqo − SigLIP2 | mrr | -0,048* | [-0,079; -0,017] |
| Marqo − SigLIP2 | tur | -0,001 | [-0,010; +0,008] |
| Marqo − SigLIP2 | renk_palet | +0,009* | [+0,004; +0,015] |

## gorsel_ayakkabi_filtre (n=300)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0,130 | 0,353 | 0,483 | 0,420 |
| hit@10 | 0,350 | 0,703 | 0,847 | 0,820 |
| recall@10 | 0,263 | 0,589 | 0,771 | 0,741 |
| mrr | 0,192 | 0,458 | 0,606 | 0,557 |
| tur | 0,856 | 0,897 | 0,911 | 0,910 |
| renk_palet | 0,659 | 0,639 | 0,611 | 0,620 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | hit@1 | +0,223* | [+0,173; +0,273] |
| FashionCLIP − CLIP | hit@10 | +0,353* | [+0,297; +0,410] |
| FashionCLIP − CLIP | recall@10 | +0,326* | [+0,279; +0,373] |
| FashionCLIP − CLIP | mrr | +0,267* | [+0,225; +0,309] |
| FashionCLIP − CLIP | tur | +0,041* | [+0,027; +0,056] |
| FashionCLIP − CLIP | renk_palet | -0,020* | [-0,027; -0,013] |
| SigLIP2 − CLIP | hit@1 | +0,353* | [+0,297; +0,410] |
| SigLIP2 − CLIP | hit@10 | +0,497* | [+0,440; +0,553] |
| SigLIP2 − CLIP | recall@10 | +0,507* | [+0,458; +0,557] |
| SigLIP2 − CLIP | mrr | +0,414* | [+0,370; +0,460] |
| SigLIP2 − CLIP | tur | +0,055* | [+0,039; +0,072] |
| SigLIP2 − CLIP | renk_palet | -0,049* | [-0,057; -0,040] |
| Marqo − CLIP | hit@1 | +0,290* | [+0,237; +0,343] |
| Marqo − CLIP | hit@10 | +0,470* | [+0,413; +0,527] |
| Marqo − CLIP | recall@10 | +0,478* | [+0,427; +0,529] |
| Marqo − CLIP | mrr | +0,366* | [+0,322; +0,411] |
| Marqo − CLIP | tur | +0,054* | [+0,039; +0,070] |
| Marqo − CLIP | renk_palet | -0,039* | [-0,048; -0,031] |
| SigLIP2 − FashionCLIP | hit@1 | +0,130* | [+0,080; +0,180] |
| SigLIP2 − FashionCLIP | hit@10 | +0,143* | [+0,097; +0,193] |
| SigLIP2 − FashionCLIP | recall@10 | +0,182* | [+0,137; +0,228] |
| SigLIP2 − FashionCLIP | mrr | +0,147* | [+0,109; +0,187] |
| SigLIP2 − FashionCLIP | tur | +0,014* | [+0,002; +0,025] |
| SigLIP2 − FashionCLIP | renk_palet | -0,028* | [-0,035; -0,022] |
| Marqo − FashionCLIP | hit@1 | +0,067* | [+0,017; +0,120] |
| Marqo − FashionCLIP | hit@10 | +0,117* | [+0,073; +0,160] |
| Marqo − FashionCLIP | recall@10 | +0,152* | [+0,111; +0,195] |
| Marqo − FashionCLIP | mrr | +0,099* | [+0,063; +0,136] |
| Marqo − FashionCLIP | tur | +0,013* | [+0,003; +0,023] |
| Marqo − FashionCLIP | renk_palet | -0,019* | [-0,025; -0,013] |
| Marqo − SigLIP2 | hit@1 | -0,063* | [-0,110; -0,020] |
| Marqo − SigLIP2 | hit@10 | -0,027 | [-0,060; +0,007] |
| Marqo − SigLIP2 | recall@10 | -0,030 | [-0,064; +0,004] |
| Marqo − SigLIP2 | mrr | -0,048* | [-0,081; -0,017] |
| Marqo − SigLIP2 | tur | -0,001 | [-0,010; +0,008] |
| Marqo − SigLIP2 | renk_palet | +0,009* | [+0,004; +0,015] |

## gorsel_ayakkabi_uygulama (n=300)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0,050 | 0,193 | 0,200 | 0,203 |
| hit@10 | 0,193 | 0,443 | 0,500 | 0,520 |
| recall@10 | 0,126 | 0,322 | 0,372 | 0,398 |
| mrr | 0,085 | 0,257 | 0,287 | 0,294 |
| tur | 0,839 | 0,877 | 0,891 | 0,887 |
| renk_palet | 0,783 | 0,752 | 0,746 | 0,742 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | hit@1 | +0,143* | [+0,107; +0,183] |
| FashionCLIP − CLIP | hit@10 | +0,250* | [+0,200; +0,300] |
| FashionCLIP − CLIP | recall@10 | +0,197* | [+0,158; +0,236] |
| FashionCLIP − CLIP | mrr | +0,172* | [+0,139; +0,207] |
| FashionCLIP − CLIP | tur | +0,037* | [+0,022; +0,054] |
| FashionCLIP − CLIP | renk_palet | -0,031* | [-0,034; -0,028] |
| SigLIP2 − CLIP | hit@1 | +0,150* | [+0,110; +0,193] |
| SigLIP2 − CLIP | hit@10 | +0,307* | [+0,257; +0,360] |
| SigLIP2 − CLIP | recall@10 | +0,246* | [+0,204; +0,290] |
| SigLIP2 − CLIP | mrr | +0,202* | [+0,167; +0,239] |
| SigLIP2 − CLIP | tur | +0,052* | [+0,034; +0,070] |
| SigLIP2 − CLIP | renk_palet | -0,038* | [-0,042; -0,034] |
| Marqo − CLIP | hit@1 | +0,153* | [+0,113; +0,197] |
| Marqo − CLIP | hit@10 | +0,327* | [+0,277; +0,380] |
| Marqo − CLIP | recall@10 | +0,273* | [+0,230; +0,318] |
| Marqo − CLIP | mrr | +0,209* | [+0,174; +0,245] |
| Marqo − CLIP | tur | +0,047* | [+0,029; +0,065] |
| Marqo − CLIP | renk_palet | -0,041* | [-0,045; -0,038] |
| SigLIP2 − FashionCLIP | hit@1 | +0,007 | [-0,027; +0,037] |
| SigLIP2 − FashionCLIP | hit@10 | +0,057* | [+0,023; +0,093] |
| SigLIP2 − FashionCLIP | recall@10 | +0,050* | [+0,023; +0,077] |
| SigLIP2 − FashionCLIP | mrr | +0,029* | [+0,005; +0,054] |
| SigLIP2 − FashionCLIP | tur | +0,015* | [+0,005; +0,025] |
| SigLIP2 − FashionCLIP | renk_palet | -0,007* | [-0,010; -0,004] |
| Marqo − FashionCLIP | hit@1 | +0,010 | [-0,020; +0,040] |
| Marqo − FashionCLIP | hit@10 | +0,077* | [+0,037; +0,117] |
| Marqo − FashionCLIP | recall@10 | +0,076* | [+0,044; +0,109] |
| Marqo − FashionCLIP | mrr | +0,036* | [+0,014; +0,060] |
| Marqo − FashionCLIP | tur | +0,010* | [+0,001; +0,019] |
| Marqo − FashionCLIP | renk_palet | -0,010* | [-0,013; -0,007] |
| Marqo − SigLIP2 | hit@1 | +0,003 | [-0,027; +0,033] |
| Marqo − SigLIP2 | hit@10 | +0,020 | [-0,007; +0,047] |
| Marqo − SigLIP2 | recall@10 | +0,026* | [+0,003; +0,052] |
| Marqo − SigLIP2 | mrr | +0,007 | [-0,014; +0,028] |
| Marqo − SigLIP2 | tur | -0,005 | [-0,012; +0,003] |
| Marqo − SigLIP2 | renk_palet | -0,004* | [-0,006; -0,001] |

## metin_ham (n=96)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,510 | 0,810 | 0,840 | 0,819 |
| renk_etiket | 0,122 | 0,179 | 0,194 | 0,177 |
| renk_piksel | 0,356 | 0,611 | 0,612 | 0,626 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,300* | [+0,247; +0,354] |
| FashionCLIP − CLIP | renk_etiket | +0,057* | [+0,031; +0,085] |
| FashionCLIP − CLIP | renk_piksel | +0,255* | [+0,200; +0,313] |
| SigLIP2 − CLIP | tur | +0,329* | [+0,270; +0,389] |
| SigLIP2 − CLIP | renk_etiket | +0,072* | [+0,042; +0,102] |
| SigLIP2 − CLIP | renk_piksel | +0,256* | [+0,196; +0,317] |
| Marqo − CLIP | tur | +0,308* | [+0,253; +0,367] |
| Marqo − CLIP | renk_etiket | +0,055* | [+0,020; +0,091] |
| Marqo − CLIP | renk_piksel | +0,270* | [+0,209; +0,329] |
| SigLIP2 − FashionCLIP | tur | +0,029 | [-0,001; +0,061] |
| SigLIP2 − FashionCLIP | renk_etiket | +0,015 | [-0,011; +0,042] |
| SigLIP2 − FashionCLIP | renk_piksel | +0,001 | [-0,033; +0,038] |
| Marqo − FashionCLIP | tur | +0,008 | [-0,018; +0,035] |
| Marqo − FashionCLIP | renk_etiket | -0,002 | [-0,033; +0,028] |
| Marqo − FashionCLIP | renk_piksel | +0,015 | [-0,018; +0,048] |
| Marqo − SigLIP2 | tur | -0,021* | [-0,042; -0,001] |
| Marqo − SigLIP2 | renk_etiket | -0,017 | [-0,045; +0,011] |
| Marqo − SigLIP2 | renk_piksel | +0,014 | [-0,016; +0,042] |

## metin_uygulama (n=96)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,899 | 0,969 | 0,967 | 0,969 |
| renk_etiket | 0,676 | 0,676 | 0,676 | 0,676 |
| renk_piksel | 0,595 | 0,695 | 0,674 | 0,686 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,070* | [+0,025; +0,122] |
| FashionCLIP − CLIP | renk_etiket | +0,000 | [+0,000; +0,000] |
| FashionCLIP − CLIP | renk_piksel | +0,100* | [+0,051; +0,154] |
| SigLIP2 − CLIP | tur | +0,068* | [+0,023; +0,120] |
| SigLIP2 − CLIP | renk_etiket | +0,000 | [+0,000; +0,000] |
| SigLIP2 − CLIP | renk_piksel | +0,079* | [+0,028; +0,136] |
| Marqo − CLIP | tur | +0,070* | [+0,026; +0,122] |
| Marqo − CLIP | renk_etiket | +0,000 | [+0,000; +0,000] |
| Marqo − CLIP | renk_piksel | +0,092* | [+0,040; +0,149] |
| SigLIP2 − FashionCLIP | tur | -0,002 | [-0,006; +0,000] |
| SigLIP2 − FashionCLIP | renk_etiket | +0,000 | [+0,000; +0,000] |
| SigLIP2 − FashionCLIP | renk_piksel | -0,021 | [-0,043; +0,000] |
| Marqo − FashionCLIP | tur | +0,000 | [-0,003; +0,003] |
| Marqo − FashionCLIP | renk_etiket | +0,000 | [+0,000; +0,000] |
| Marqo − FashionCLIP | renk_piksel | -0,008 | [-0,032; +0,015] |
| Marqo − SigLIP2 | tur | +0,002 | [+0,000; +0,005] |
| Marqo − SigLIP2 | renk_etiket | +0,000 | [+0,000; +0,000] |
| Marqo − SigLIP2 | renk_piksel | +0,013 | [-0,008; +0,034] |

## metin_aciklama (n=200)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| hit@1 | 0,025 | 0,100 | 0,085 | 0,175 |
| hit@10 | 0,130 | 0,350 | 0,260 | 0,465 |
| recall@10 | 0,037 | 0,147 | 0,113 | 0,228 |
| mrr | 0,049 | 0,167 | 0,132 | 0,243 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | hit@1 | +0,075* | [+0,030; +0,120] |
| FashionCLIP − CLIP | hit@10 | +0,220* | [+0,145; +0,295] |
| FashionCLIP − CLIP | recall@10 | +0,110* | [+0,075; +0,146] |
| FashionCLIP − CLIP | mrr | +0,118* | [+0,075; +0,162] |
| SigLIP2 − CLIP | hit@1 | +0,060* | [+0,020; +0,105] |
| SigLIP2 − CLIP | hit@10 | +0,130* | [+0,060; +0,200] |
| SigLIP2 − CLIP | recall@10 | +0,076* | [+0,046; +0,107] |
| SigLIP2 − CLIP | mrr | +0,083* | [+0,039; +0,128] |
| Marqo − CLIP | hit@1 | +0,150* | [+0,095; +0,205] |
| Marqo − CLIP | hit@10 | +0,335* | [+0,260; +0,405] |
| Marqo − CLIP | recall@10 | +0,191* | [+0,150; +0,235] |
| Marqo − CLIP | mrr | +0,194* | [+0,141; +0,248] |
| SigLIP2 − FashionCLIP | hit@1 | -0,015 | [-0,070; +0,040] |
| SigLIP2 − FashionCLIP | hit@10 | -0,090* | [-0,160; -0,015] |
| SigLIP2 − FashionCLIP | recall@10 | -0,034 | [-0,071; +0,002] |
| SigLIP2 − FashionCLIP | mrr | -0,035 | [-0,086; +0,016] |
| Marqo − FashionCLIP | hit@1 | +0,075* | [+0,020; +0,130] |
| Marqo − FashionCLIP | hit@10 | +0,115* | [+0,045; +0,185] |
| Marqo − FashionCLIP | recall@10 | +0,081* | [+0,047; +0,114] |
| Marqo − FashionCLIP | mrr | +0,077* | [+0,028; +0,125] |
| Marqo − SigLIP2 | hit@1 | +0,090* | [+0,040; +0,145] |
| Marqo − SigLIP2 | hit@10 | +0,205* | [+0,135; +0,275] |
| Marqo − SigLIP2 | recall@10 | +0,115* | [+0,081; +0,150] |
| Marqo − SigLIP2 | mrr | +0,112* | [+0,065; +0,159] |

## hibrit_kiyafet_ham (n=71)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,559 | 0,677 | 0,768 | 0,777 |
| renk_etiket | 0,079 | 0,103 | 0,076 | 0,086 |
| renk_piksel | 0,215 | 0,286 | 0,232 | 0,263 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,118* | [+0,062; +0,175] |
| FashionCLIP − CLIP | renk_etiket | +0,024* | [+0,001; +0,046] |
| FashionCLIP − CLIP | renk_piksel | +0,070* | [+0,028; +0,115] |
| SigLIP2 − CLIP | tur | +0,208* | [+0,145; +0,273] |
| SigLIP2 − CLIP | renk_etiket | -0,003 | [-0,025; +0,018] |
| SigLIP2 − CLIP | renk_piksel | +0,017 | [-0,024; +0,059] |
| Marqo − CLIP | tur | +0,218* | [+0,156; +0,280] |
| Marqo − CLIP | renk_etiket | +0,007 | [-0,014; +0,028] |
| Marqo − CLIP | renk_piksel | +0,048* | [+0,001; +0,094] |
| SigLIP2 − FashionCLIP | tur | +0,090* | [+0,046; +0,135] |
| SigLIP2 − FashionCLIP | renk_etiket | -0,027* | [-0,046; -0,008] |
| SigLIP2 − FashionCLIP | renk_piksel | -0,054* | [-0,086; -0,023] |
| Marqo − FashionCLIP | tur | +0,100* | [+0,061; +0,139] |
| Marqo − FashionCLIP | renk_etiket | -0,017 | [-0,039; +0,004] |
| Marqo − FashionCLIP | renk_piksel | -0,023 | [-0,056; +0,010] |
| Marqo − SigLIP2 | tur | +0,010 | [-0,020; +0,041] |
| Marqo − SigLIP2 | renk_etiket | +0,010 | [-0,011; +0,032] |
| Marqo − SigLIP2 | renk_piksel | +0,031* | [+0,003; +0,059] |

## hibrit_kiyafet_yuzde50 (n=71)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,539 | 0,623 | 0,628 | 0,631 |
| renk_etiket | 0,370 | 0,407 | 0,414 | 0,415 |
| renk_piksel | 0,310 | 0,383 | 0,358 | 0,385 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,083* | [+0,046; +0,123] |
| FashionCLIP − CLIP | renk_etiket | +0,037* | [+0,014; +0,063] |
| FashionCLIP − CLIP | renk_piksel | +0,073* | [+0,032; +0,118] |
| SigLIP2 − CLIP | tur | +0,089* | [+0,044; +0,138] |
| SigLIP2 − CLIP | renk_etiket | +0,044* | [+0,011; +0,083] |
| SigLIP2 − CLIP | renk_piksel | +0,048* | [+0,010; +0,089] |
| Marqo − CLIP | tur | +0,092* | [+0,048; +0,139] |
| Marqo − CLIP | renk_etiket | +0,045* | [+0,015; +0,080] |
| Marqo − CLIP | renk_piksel | +0,075* | [+0,030; +0,124] |
| SigLIP2 − FashionCLIP | tur | +0,006 | [-0,017; +0,031] |
| SigLIP2 − FashionCLIP | renk_etiket | +0,007 | [-0,014; +0,031] |
| SigLIP2 − FashionCLIP | renk_piksel | -0,025 | [-0,061; +0,007] |
| Marqo − FashionCLIP | tur | +0,008 | [-0,018; +0,035] |
| Marqo − FashionCLIP | renk_etiket | +0,008 | [-0,017; +0,034] |
| Marqo − FashionCLIP | renk_piksel | +0,001 | [-0,031; +0,034] |
| Marqo − SigLIP2 | tur | +0,003 | [-0,018; +0,024] |
| Marqo − SigLIP2 | renk_etiket | +0,001 | [-0,018; +0,021] |
| Marqo − SigLIP2 | renk_piksel | +0,027 | [-0,006; +0,062] |

## hibrit_kiyafet_otomatik (n=71)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,576 | 0,621 | 0,625 | 0,625 |
| renk_etiket | 0,376 | 0,407 | 0,421 | 0,418 |
| renk_piksel | 0,190 | 0,224 | 0,231 | 0,225 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,045* | [+0,011; +0,083] |
| FashionCLIP − CLIP | renk_etiket | +0,031* | [+0,003; +0,062] |
| FashionCLIP − CLIP | renk_piksel | +0,034* | [+0,000; +0,072] |
| SigLIP2 − CLIP | tur | +0,049* | [+0,014; +0,087] |
| SigLIP2 − CLIP | renk_etiket | +0,045* | [+0,015; +0,079] |
| SigLIP2 − CLIP | renk_piksel | +0,041* | [+0,003; +0,082] |
| Marqo − CLIP | tur | +0,049* | [+0,011; +0,093] |
| Marqo − CLIP | renk_etiket | +0,042* | [+0,014; +0,076] |
| Marqo − CLIP | renk_piksel | +0,035 | [-0,001; +0,075] |
| SigLIP2 − FashionCLIP | tur | +0,004 | [-0,024; +0,032] |
| SigLIP2 − FashionCLIP | renk_etiket | +0,014 | [-0,010; +0,039] |
| SigLIP2 − FashionCLIP | renk_piksel | +0,007 | [-0,024; +0,038] |
| Marqo − FashionCLIP | tur | +0,004 | [-0,025; +0,031] |
| Marqo − FashionCLIP | renk_etiket | +0,011 | [-0,011; +0,035] |
| Marqo − FashionCLIP | renk_piksel | +0,001 | [-0,028; +0,031] |
| Marqo − SigLIP2 | tur | +0,000 | [-0,017; +0,017] |
| Marqo − SigLIP2 | renk_etiket | -0,003 | [-0,015; +0,010] |
| Marqo − SigLIP2 | renk_piksel | -0,006 | [-0,027; +0,015] |

## hibrit_ayakkabi_ham (n=60)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,738 | 0,825 | 0,862 | 0,855 |
| ana_renk | 0,378 | 0,363 | 0,215 | 0,265 |
| renk_piksel | 0,473 | 0,472 | 0,290 | 0,375 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,087* | [+0,035; +0,138] |
| FashionCLIP − CLIP | ana_renk | -0,015 | [-0,068; +0,037] |
| FashionCLIP − CLIP | renk_piksel | -0,002 | [-0,058; +0,052] |
| SigLIP2 − CLIP | tur | +0,123* | [+0,068; +0,180] |
| SigLIP2 − CLIP | ana_renk | -0,163* | [-0,218; -0,112] |
| SigLIP2 − CLIP | renk_piksel | -0,183* | [-0,245; -0,127] |
| Marqo − CLIP | tur | +0,117* | [+0,058; +0,173] |
| Marqo − CLIP | ana_renk | -0,113* | [-0,167; -0,063] |
| Marqo − CLIP | renk_piksel | -0,098* | [-0,155; -0,043] |
| SigLIP2 − FashionCLIP | tur | +0,037* | [+0,003; +0,072] |
| SigLIP2 − FashionCLIP | ana_renk | -0,148* | [-0,197; -0,102] |
| SigLIP2 − FashionCLIP | renk_piksel | -0,182* | [-0,225; -0,137] |
| Marqo − FashionCLIP | tur | +0,030 | [-0,005; +0,065] |
| Marqo − FashionCLIP | ana_renk | -0,098* | [-0,142; -0,057] |
| Marqo − FashionCLIP | renk_piksel | -0,097* | [-0,140; -0,055] |
| Marqo − SigLIP2 | tur | -0,007 | [-0,030; +0,015] |
| Marqo − SigLIP2 | ana_renk | +0,050* | [+0,022; +0,078] |
| Marqo − SigLIP2 | renk_piksel | +0,085* | [+0,048; +0,122] |

## hibrit_ayakkabi_yuzde50 (n=60)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,655 | 0,720 | 0,698 | 0,720 |
| ana_renk | 0,765 | 0,780 | 0,733 | 0,743 |
| renk_piksel | 0,842 | 0,858 | 0,818 | 0,833 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,065* | [+0,022; +0,112] |
| FashionCLIP − CLIP | ana_renk | +0,015 | [-0,047; +0,080] |
| FashionCLIP − CLIP | renk_piksel | +0,017 | [-0,033; +0,070] |
| SigLIP2 − CLIP | tur | +0,043 | [-0,002; +0,090] |
| SigLIP2 − CLIP | ana_renk | -0,032 | [-0,103; +0,038] |
| SigLIP2 − CLIP | renk_piksel | -0,023 | [-0,088; +0,042] |
| Marqo − CLIP | tur | +0,065* | [+0,017; +0,115] |
| Marqo − CLIP | ana_renk | -0,022 | [-0,093; +0,050] |
| Marqo − CLIP | renk_piksel | -0,008 | [-0,065; +0,052] |
| SigLIP2 − FashionCLIP | tur | -0,022 | [-0,063; +0,018] |
| SigLIP2 − FashionCLIP | ana_renk | -0,047 | [-0,105; +0,012] |
| SigLIP2 − FashionCLIP | renk_piksel | -0,040 | [-0,088; +0,005] |
| Marqo − FashionCLIP | tur | +0,000 | [-0,032; +0,030] |
| Marqo − FashionCLIP | ana_renk | -0,037 | [-0,082; +0,012] |
| Marqo − FashionCLIP | renk_piksel | -0,025 | [-0,063; +0,015] |
| Marqo − SigLIP2 | tur | +0,022 | [-0,015; +0,058] |
| Marqo − SigLIP2 | ana_renk | +0,010 | [-0,030; +0,053] |
| Marqo − SigLIP2 | renk_piksel | +0,015 | [-0,020; +0,053] |

## hibrit_ayakkabi_otomatik (n=60)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,702 | 0,748 | 0,728 | 0,745 |
| ana_renk | 0,390 | 0,410 | 0,437 | 0,423 |
| renk_piksel | 0,485 | 0,520 | 0,542 | 0,553 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,047* | [+0,007; +0,095] |
| FashionCLIP − CLIP | ana_renk | +0,020 | [-0,048; +0,085] |
| FashionCLIP − CLIP | renk_piksel | +0,035 | [-0,037; +0,103] |
| SigLIP2 − CLIP | tur | +0,027 | [-0,003; +0,058] |
| SigLIP2 − CLIP | ana_renk | +0,047 | [-0,012; +0,103] |
| SigLIP2 − CLIP | renk_piksel | +0,057 | [-0,002; +0,113] |
| Marqo − CLIP | tur | +0,043* | [+0,008; +0,082] |
| Marqo − CLIP | ana_renk | +0,033 | [-0,028; +0,092] |
| Marqo − CLIP | renk_piksel | +0,068* | [+0,007; +0,125] |
| SigLIP2 − FashionCLIP | tur | -0,020 | [-0,057; +0,012] |
| SigLIP2 − FashionCLIP | ana_renk | +0,027 | [-0,025; +0,080] |
| SigLIP2 − FashionCLIP | renk_piksel | +0,022 | [-0,028; +0,075] |
| Marqo − FashionCLIP | tur | -0,003 | [-0,030; +0,022] |
| Marqo − FashionCLIP | ana_renk | +0,013 | [-0,032; +0,060] |
| Marqo − FashionCLIP | renk_piksel | +0,033 | [-0,007; +0,075] |
| Marqo − SigLIP2 | tur | +0,017 | [-0,010; +0,048] |
| Marqo − SigLIP2 | ana_renk | -0,013 | [-0,045; +0,018] |
| Marqo − SigLIP2 | renk_piksel | +0,012 | [-0,015; +0,038] |

## gercek_ham (n=34)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,409 | 0,538 | 0,506 | 0,491 |
| renk_palet | 0,517 | 0,572 | 0,556 | 0,567 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,129* | [+0,044; +0,221] |
| FashionCLIP − CLIP | renk_palet | +0,055* | [+0,031; +0,080] |
| SigLIP2 − CLIP | tur | +0,097* | [+0,006; +0,197] |
| SigLIP2 − CLIP | renk_palet | +0,039* | [+0,014; +0,064] |
| Marqo − CLIP | tur | +0,082 | [-0,026; +0,191] |
| Marqo − CLIP | renk_palet | +0,050* | [+0,023; +0,076] |
| SigLIP2 − FashionCLIP | tur | -0,032 | [-0,094; +0,029] |
| SigLIP2 − FashionCLIP | renk_palet | -0,016 | [-0,037; +0,004] |
| Marqo − FashionCLIP | tur | -0,047 | [-0,132; +0,035] |
| Marqo − FashionCLIP | renk_palet | -0,005 | [-0,024; +0,016] |
| Marqo − SigLIP2 | tur | -0,015 | [-0,074; +0,044] |
| Marqo − SigLIP2 | renk_palet | +0,011 | [-0,010; +0,032] |

## gercek_filtre (n=34)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,391 | 0,506 | 0,521 | 0,471 |
| renk_palet | 0,500 | 0,559 | 0,552 | 0,562 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,115* | [+0,024; +0,215] |
| FashionCLIP − CLIP | renk_palet | +0,059* | [+0,033; +0,087] |
| SigLIP2 − CLIP | tur | +0,129* | [+0,035; +0,232] |
| SigLIP2 − CLIP | renk_palet | +0,052* | [+0,023; +0,083] |
| Marqo − CLIP | tur | +0,079 | [-0,026; +0,188] |
| Marqo − CLIP | renk_palet | +0,062* | [+0,033; +0,092] |
| SigLIP2 − FashionCLIP | tur | +0,015 | [-0,068; +0,100] |
| SigLIP2 − FashionCLIP | renk_palet | -0,007 | [-0,027; +0,013] |
| Marqo − FashionCLIP | tur | -0,035 | [-0,138; +0,062] |
| Marqo − FashionCLIP | renk_palet | +0,003 | [-0,013; +0,020] |
| Marqo − SigLIP2 | tur | -0,050 | [-0,118; +0,018] |
| Marqo − SigLIP2 | renk_palet | +0,010 | [-0,009; +0,028] |

## gercek_uygulama (n=34)

| Ölçüt | CLIP | FashionCLIP | SigLIP2 | Marqo |
|---|---|---|---|---|
| tur | 0,332 | 0,500 | 0,485 | 0,415 |
| renk_palet | 0,689 | 0,706 | 0,713 | 0,715 |

| Karşılaştırma | Ölçüt | Fark | %95 aralık |
|---|---|---|---|
| FashionCLIP − CLIP | tur | +0,168* | [+0,079; +0,259] |
| FashionCLIP − CLIP | renk_palet | +0,018* | [+0,002; +0,032] |
| SigLIP2 − CLIP | tur | +0,153* | [+0,071; +0,238] |
| SigLIP2 − CLIP | renk_palet | +0,024* | [+0,008; +0,040] |
| Marqo − CLIP | tur | +0,082 | [-0,012; +0,179] |
| Marqo − CLIP | renk_palet | +0,026* | [+0,013; +0,038] |
| SigLIP2 − FashionCLIP | tur | -0,015 | [-0,074; +0,047] |
| SigLIP2 − FashionCLIP | renk_palet | +0,007 | [-0,005; +0,018] |
| Marqo − FashionCLIP | tur | -0,085* | [-0,168; -0,003] |
| Marqo − FashionCLIP | renk_palet | +0,008 | [-0,004; +0,021] |
| Marqo − SigLIP2 | tur | -0,071* | [-0,126; -0,012] |
| Marqo − SigLIP2 | renk_palet | +0,001 | [-0,008; +0,012] |
