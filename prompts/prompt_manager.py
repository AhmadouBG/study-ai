import os
import frontmatter
from jinja2 import Environment, FileSystemLoader, meta


class PromptManager:
    
    @staticmethod
    def _get_templates_dir():
        default_dir = os.path.join(os.path.dirname(__file__), "templates")
        return os.getenv("PROMPTS_DIR", default_dir)
    
    @staticmethod
    def get_prompt(template_name: str, **kwargs) -> str:
        templates_dir = PromptManager._get_templates_dir()
        env = Environment(loader=FileSystemLoader(templates_dir))
        try:
            template = env.get_template(f"{template_name}.j2")
            return template.render(**kwargs)
        except Exception as e:
            raise ValueError(f"Error rendering template {template_name}: {e}")
    
    @staticmethod
    def get_template_info(template_name: str) -> dict:
        templates_dir = PromptManager._get_templates_dir()
        env = Environment(loader=FileSystemLoader(templates_dir))
        
        template_source = env.loader.get_source(env, f"{template_name}.j2")[0]
        post = frontmatter.parse(template_source)
        ast = env.parse(post.content)        
        variables = meta.find_undeclared_variables(ast)
        
        return {
            "name": template_name,
            "description": post.metadata.get("description", "No description"),
            "author": post.metadata.get("author", "No author"),
            "version": post.metadata.get("version", "No version"),
            "content": post.content,
            "variables": list(variables),
            "frontmatter": post.metadata,
        }
