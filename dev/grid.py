import sys; from PIL import Image
n=sys.argv[2:]; i=[Image.open(f'/home/user/carambolage/out/{c}.png').convert('RGB') for c in n]; w,h=i[0].size; W=int(sys.argv[1]); s=W/w; o=Image.new('RGB',(W*2,int(h*s)*((len(i)+1)//2)))
for k,x in enumerate(i): o.paste(x.resize((W,int(h*s))),((k%2)*W,k//2*int(h*s)))
import os; o.save(os.environ.get('G','/home/user/carambolage/out/grid.png'))
