import os, json, shutil, urllib.request, zipfile, subprocess
from pathlib import Path
from PIL import Image

os.chdir(os.path.dirname(os.path.abspath(__file__)))

def get_version(mcversion):
    if not mcversion in ("latest-release", "latest-snapshot"):
        return mcversion
    else:
        version_manifest = json.load(urllib.request.urlopen("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"))
        if mcversion == "latest-release":
            return version_manifest["latest"]["release"]
        elif mcversion == "latest-snapshot":
            return version_manifest["latest"]["snapshot"]        

def get_version_data(mcversion):
    version_data_response = urllib.request.urlopen(f"https://raw.githubusercontent.com/misode/mcmeta/summary/versions/data.json")
    all_version_data = json.load(version_data_response)
    return next((version for version in all_version_data if version["id"] == mcversion),None)

def get_registry_data(mcversion,registry):
    registry_response = urllib.request.urlopen(f"https://raw.githubusercontent.com/misode/mcmeta/{mcversion}-registries/{registry}/data.json")
    return(json.load(registry_response))

def get_version_info(mcversion):
    version_manifest = json.load(urllib.request.urlopen("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"))

    version = next((item for item in version_manifest["versions"] if item["id"] == mcversion), None)

    if version == None:
        print(f"--{mcversion} does not exist in version manifest!")
        return(None)

    return(json.load(urllib.request.urlopen(version["url"])))

def get_client(mcversion,directory):
    if not Path(f"{directory}/{mcversion}/client.jar").is_file():
        version_info = get_version_info(mcversion)
        version_client = version_info["downloads"]["client"]["url"]
        Path(f"{directory}/{mcversion}").mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(version_client,f"{directory}/{mcversion}/client.jar")

def get_server(mcversion,directory):
    if not Path(f"{directory}/{mcversion}/server.jar").is_file():
        version_info = get_version_info(mcversion)
        version_server = version_info["downloads"]["server"]["url"]
        Path(f"{directory}/{mcversion}").mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(version_server,f"{directory}/{mcversion}/server.jar")

def unpack_client(mcversion,directory,extract_paths=""):
    get_client(mcversion,directory)

    with zipfile.ZipFile(f"{directory}/{mcversion}/client.jar","r") as jar:
        files_to_extract = [item for item in jar.namelist() if item.startswith(extract_paths) and not extract_paths == ""]
        jar.extractall(path=directory,members=files_to_extract)

def datagen_reports(mcversion,directory):
    if Path(f"{directory}/generated").is_dir(): return
    
    get_server(mcversion,directory)

    subprocess.run(["java","-DbundlerMainClass=net.minecraft.data.Main","-jar",f"{mcversion}/server.jar","--reports"],cwd=directory)

def datagen_libraries(mcversion,directory):
    if Path(f"{directory}/libraries").is_dir(): return
    
    get_server(mcversion,directory)

    subprocess.run(["java","-DbundlerMainClass=net.minecraft.data.Main","-jar",f"{mcversion}/server.jar","--help"],cwd=directory)

def import_config_settings(module="all"):
    if not Path("blpack_config.json").is_file(): return {}

    with open("blpack_config.json") as config_json:
        config = json.load(config_json)

    if module == "all": return config

    if not module in config: return {}
    
    return config[module]

def import_config_version():
    if not Path("blpack_config.json").is_file(): return get_version("latest-snapshot")

    with open("blpack_config.json") as config_json:
        config = json.load(config_json)

    if not "version" in config: return get_version("latest-snapshot")
    
    return get_version(config["version"])

def import_config_modules():
    if not Path("blpack_config.json").is_file(): return []

    with open("blpack_config.json") as config_json:
        config = json.load(config_json)

    config_modules = []
    for module in config:
        if module[:5] == "data/" or module[:7] == "assets/":
            config_modules.append(module)

    if len(config_modules) == 0: return []
    
    return config_modules

def read_json(path):
    if not Path(path).suffix == ".json":
        path += ".json"
    with open(path,"r") as json_file:
        return json.load(json_file)

def add_path(path):
    if not Path(path).is_dir():
        shutil.rmtree(path, ignore_errors=True)
        Path(path).mkdir(parents=True, exist_ok=True)

def remove_paths(path_list):
    if isinstance(path_list,str):
        path_list = [path_list]

    for path in path_list:
        if Path(path).exists():
            path_parent = Path(path).parent

            if Path(path).is_dir(): shutil.rmtree(path,ignore_errors=True)
            elif Path(path).is_file(): os.remove(path)
            print(f"--Removed {path}")

            if not any(subpath.is_file() for subpath in path_parent.rglob("*")):
                shutil.rmtree(path_parent,ignore_errors=True)
                print(f"--Removed {path_parent}")


def string_to_file(string,path,file_name):
    Path(path).mkdir(parents=True, exist_ok=True)

    if not path[-2:-1] in ["/", "\\"]:
        path += "/"

    with open(path+file_name, "w", encoding="utf-8") as output_file:
        output_file.write(string)

def json_to_file(json_object,path,file_name):
    Path(path).mkdir(parents=True, exist_ok=True)

    if not path[-2:-1] in ["/", "\\"]:
        path += "/"

    if not file_name[-5:] == ".json":
            file_name += ".json"

    with open(f"{path}{file_name}", "w", encoding="utf-8") as output_file:
        json.dump(json_object,output_file,indent=4)

def mcfunction_append(path,function,command):
    if not path[-2:-1] in ["/", "\\"]:
        file_path = f"{path}/{function}.mcfunction"
    else:
        file_path = f"{path}{function}.mcfunction"

    if Path(file_path).is_file():
        with open(file_path, "r", encoding="utf-8") as mcfunction:
            mcfunction_contents = mcfunction.read()

            if not command in mcfunction_contents:
                mcfunction_contents += f"\n{command}"
                with open(file_path, "w", encoding="utf-8") as new_mcfunction:
                    new_mcfunction.write(mcfunction_contents)
    else:
        string_to_file(command,path,f"{function}.mcfunction")

def tag_append(path,tag,append_value):
    if not path[-2:-1] in ["/", "\\"]:
        file_path = f"{path}/{tag}.json"
    else:
        file_path = f"{path}{tag}.json"
    
    if Path(file_path).is_file():
        with open(file_path, "r", encoding="utf-8") as tag_json:
            new_tag = json.load(tag_json)
            if not append_value in new_tag["values"]:
                new_tag["values"].append(append_value)
                new_tag["values"].sort()
                with open(file_path, "w") as new_tag_json:
                    json.dump(new_tag,new_tag_json,indent=4)
    else:
        Path(path).mkdir(parents=True, exist_ok=True)

        new_tag = {"values":[append_value]}

        with open(file_path, "w") as new_tag_json:
            json.dump(new_tag,new_tag_json,indent=4)

def export_registry(config,data,storage_name,type=None,tag_name=None):
    if not storage_name in config: return
    
    if "storage" in config[storage_name]:
        string_to_file(f"data modify storage blpack:registry all.{storage_name} set value {data}","data/blpack/function/registry",f"{storage_name}.mcfunction")
        tag_append("data/blpack/tags/function","load",f"blpack:registry/{storage_name}")

    if "tag" in config[storage_name] and not type == None:
        if tag_name == None: tag_name = storage_name
        json_to_file({"values":data},f"data/blpack/tags/{type}",tag_name)

def no_namespace(string):
    if string.startswith("minecraft:"): return string[10:]
    else: return (string)

def iterate_list(list,function):
    new_list = []
    for item in list:
        new_list.append(function(item))
    return new_list

def average_color(file_name):
    total_red = 0
    total_blue = 0
    total_green = 0
    counted_pixels = 0

    raw_texture = Image.open(file_name)
    rgb_texture = raw_texture.convert('RGBA')
    width, height = rgb_texture.size

    for x in range(0, width):
        for y in range(0, height):
            r, g, b, a = rgb_texture.getpixel((x,y))

            if not a == 0:
                total_red += r * (255/a)
                total_green += g * (255/a)
                total_blue += b * (255/a)
                counted_pixels += 1

    if not counted_pixels == 0:
        avg_red = round(total_red / counted_pixels)
        avg_green = round(total_green / counted_pixels)
        avg_blue = round(total_blue / counted_pixels)

        return((avg_red,avg_green,avg_blue))
    else:
        return((0,0,0))