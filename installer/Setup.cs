using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Windows.Forms;
using System.Drawing;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using Microsoft.Win32;
[assembly:AssemblyTitle("Civ7 Modding Agent Setup")]
[assembly:AssemblyVersion("0.2.0.0")]
[assembly:AssemblyCompany("zh19980811")]
class Setup : Form {
    static bool zh=System.Globalization.CultureInfo.CurrentUICulture.TwoLetterISOLanguageName=="zh";
    static string T(string cn,string en){return zh?cn:en;}
    CheckBox[] choices=new CheckBox[6];
    string[] keys={"codex","cline","cli","cursor","claude","json"};
    TextBox game,saves;
    CheckBox live;
    Button install;
    Label status;
    ProgressBar progress;
    bool busy=false;
    static string Join(string a,string b){return Path.Combine(a,b);}
    static string Root(){return Join(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Civ7ModdingAgent");}
    static string FindModules(){
        string steam=Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","SteamPath","") as string;
        if(String.IsNullOrEmpty(steam))return "";
        string sub=@"steamapps\common\Sid Meier's Civilization VII\Base\modules";
        if(Directory.Exists(Join(steam,sub)))return Join(steam,sub);
        try{
            foreach(string l in File.ReadLines(Join(steam,"steamapps/libraryfolders.vdf"))){
                string[] parts=l.Split('"');
                if(parts.Length>3 && parts[1]=="path"){
                    string p=Join(parts[3].Replace(@"\\",@"\"),sub);
                    if(Directory.Exists(p))return p;
                }
            }
        }catch(IOException){}
        return "";
    }
    Label Caption(string txt,int y){
        Label c=new Label{Text=txt,AutoSize=false,Location=new Point(28,y),Size=new Size(606,32)};
        Controls.Add(c);return c;
    }
    TextBox Folder(string value,int y){
        TextBox f=new TextBox{Text=value,Location=new Point(28,y),Width=500};
        var b=new Button{Text=T("浏览…","Browse…"),Location=new Point(538,y-2),Size=new Size(96,32)};
        b.Click+=(s,e)=>{using(var dialog=new FolderBrowserDialog{SelectedPath=f.Text,ShowNewFolderButton=false}){
            if(dialog.ShowDialog()==DialogResult.OK)f.Text=dialog.SelectedPath;
        }};
        Controls.Add(f);Controls.Add(b);return f;
    }
    Setup(){
        Text="Civ7 Modding Agent   /   0.2.0";
        Font=new Font(zh?"Microsoft YaHei UI":"Segoe UI",10);
        AutoScaleMode=AutoScaleMode.Font;
        ClientSize=new Size(666,550);FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;
        StartPosition=FormStartPosition.CenterScreen;BackColor=Color.White;
        Label title=Caption(T("连接你的 AI 客户端","Connect your AI clients"),20);
        title.Font=new Font(Font.FontFamily,15,FontStyle.Bold);
        Caption(T("先关闭所选客户端。安装前将备份现有配置，默认只读。","Close selected clients first. Settings are backed up. Defaults to read-only."),62);
        string[] names={"Codex","Cline · VS Code","Cline CLI","Cursor","Claude Desktop",T("导出 JSON · Cherry 等","Export JSON / Cherry")};
        for(int i=0;i<6;i++){
            choices[i]=new CheckBox{Text=names[i],Location=new Point(28+i%3*204,98+i/3*34),Size=new Size(202,30)};
            Controls.Add(choices[i]);
        }
        Caption(T("游戏 Base\\modules 目录（留空可跳过源码索引）","Game Base\\modules folder (leave empty to skip indexing)"),182);
        game=Folder(FindModules(),211);
        live=new CheckBox{Text=T("启用实机测试（会开启单人局、轮换自动存档并退出游戏）","Enable live tests (starts a game, rotates autosaves and exits)"),Location=new Point(28,263),Size=new Size(605,32)};
        Controls.Add(live);
        Caption(T("单人存档目录（实机测试前请另行备份）","Saves folder (make an independent backup before live tests)"),305);
        saves=Folder(Join(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),@"My Games\Sid Meier's Civilization VII\Saves\Single"),336);
        progress=new ProgressBar{Location=new Point(28,399),Size=new Size(606,6)};
        Controls.Add(progress);
        status=Caption(T("仅写入当前用户目录。不会上传模组。","Per-user installation. No Workshop uploads."),431);
        status.Height=94;status.Width=408;
        install=new Button{Text=T("安装并验证","Install and verify"),Size=new Size(179,48),Location=new Point(455,445),
            FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(15,85,83),ForeColor=Color.White};
        Controls.Add(install);install.Click+=Install;
        FormClosing+=(s,e)=>{e.Cancel=busy;};
    }
    static string Arg(string p){
        if(String.IsNullOrWhiteSpace(p))return "-";
        p=Path.GetFullPath(p.Trim().Trim('"')).TrimEnd('\\','/');
        if(!Directory.Exists(p))throw new DirectoryNotFoundException(p);
        return "\""+p+"\"";
    }
    static string Deploy(string folder,string options){
        Directory.CreateDirectory(folder);
        using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload"))
        using(var z=new ZipArchive(stream,ZipArchiveMode.Read)){z.ExtractToDirectory(folder);}
        var pi=new ProcessStartInfo(Join(folder,"python.exe"),"-I -B configure.py "+options){
            WorkingDirectory=folder,CreateNoWindow=true,UseShellExecute=false,RedirectStandardOutput=true,RedirectStandardError=true,
            StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8};
        using(var p=Process.Start(pi)){
            var err=p.StandardError.ReadToEndAsync();string output=p.StandardOutput.ReadToEnd();p.WaitForExit();
            if(p.ExitCode!=0)throw new Exception(output+"\n"+err.Result);
            return output;
        }
    }
    async void Install(object sender,EventArgs e){
        var names=new System.Collections.Generic.List<string>();
        for(int i=0;i<6;i++)if(choices[i].Checked)names.Add(keys[i]);
        if(names.Count==0){status.Text=T("请勾选客户端或导出 JSON。","Select a client or export JSON.");return;}
        try{
            string options=String.Join(",",names)+" "+Arg(game.Text)+(live.Checked?" 1 "+Arg(saves.Text):" 0 -");
            string folder=Join(Root(),"v020-"+Guid.NewGuid().ToString("N").Substring(0,12));
            busy=true;foreach(Control c in Controls)if(!(c is Label || c is ProgressBar))c.Enabled=false;
            progress.Style=ProgressBarStyle.Marquee;status.Text=T("正在解压、建立索引并验证 MCP…","Extracting, indexing and verifying MCP…");
            string result=await Task.Run(()=>Deploy(folder,options));
            status.Text=T("安装完成。重启客户端后打开新对话。","Installed. Restart the client and open a new chat.");
            MessageBox.Show(status.Text+"\n\n"+result+"\n"+folder,Text);
            if(names.Contains("json"))Process.Start("explorer.exe","/select,\""+Join(folder,"mcp-import.json")+"\"");
            busy=false;Close();
        }catch(Exception ex){
            busy=false;foreach(Control c in Controls)c.Enabled=true;
            progress.Style=ProgressBarStyle.Blocks;status.Text=T("安装未完成。请检查路径及配置格式。","Setup incomplete. Check paths and configuration.");
            MessageBox.Show(ex.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Error);
        }
    }
    [STAThread] static int Main(string[] args){
        Application.EnableVisualStyles();
        if(args.Length==1 && args[0]=="--self-test"){
            try{
                using(var form=new Setup()){
                    string d=Join(Path.GetTempPath(),"Civ7QA-"+Guid.NewGuid().ToString("N"));
                    string result=Deploy(d,"json "+Arg(form.game.Text)+" 0 -");
                    File.WriteAllText(Join(d,"result.txt"),result);
                    return result.Contains("MCP OK")?0:1;
                }
            }catch(Exception){return 2;}
        }
        Application.Run(new Setup());return 0;
    }
}
